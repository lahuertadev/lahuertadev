import React, { useState } from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import AddressField from '.';
import { EMPTY_ADDRESS } from '../../utils/address';

// Google simulado: la API cargada y la librería places con una sugerencia.
const mockFetchSuggestions = jest.fn();
const mockFetchFields = jest.fn();
let mockStatus = 'LOADED';

jest.mock('../../constants/googleMaps', () => ({
  ...jest.requireActual('../../constants/googleMaps'),
  GOOGLE_MAPS_API_KEY: 'test-key',
  ADDRESS_SEARCH_DEBOUNCE_MS: 0,
}));

jest.mock('@vis.gl/react-google-maps', () => ({
  APILoadingStatus: { NOT_LOADED: 'NOT_LOADED', LOADING: 'LOADING', LOADED: 'LOADED', FAILED: 'FAILED', AUTH_FAILURE: 'AUTH_FAILURE' },
  useApiLoadingStatus: () => mockStatus,
  useMapsLibrary: () => ({
    AutocompleteSessionToken: function AutocompleteSessionToken() {},
    AutocompleteSuggestion: { fetchAutocompleteSuggestions: (...args) => mockFetchSuggestions(...args) },
  }),
}));

// El mapa real necesita Google: acá alcanza con saber qué dirección muestra.
jest.mock('./AddressMap', () => ({ address }) => <div data-testid="map">{`${address.latitud},${address.longitud}`}</div>);

const PLACE = {
  id: 'place-1',
  addressComponents: [
    { longText: '14500', types: ['street_number'] },
    { longText: 'Avenida Rivadavia', types: ['route'] },
    { longText: 'Ramos Mejía', types: ['locality'] },
    { longText: 'La Matanza', types: ['administrative_area_level_2'] },
    { longText: 'Provincia de Buenos Aires', types: ['administrative_area_level_1'] },
  ],
  formattedAddress: 'Av. Rivadavia 14500, Ramos Mejía, Provincia de Buenos Aires, Argentina',
  location: { lat: () => -34.6413, lng: () => -58.564 },
};

const prediction = {
  placeId: 'place-1',
  mainText: { text: 'Av. Rivadavia 14500' },
  secondaryText: { text: 'Ramos Mejía, Provincia de Buenos Aires' },
  toPlace: () => ({ ...PLACE, fetchFields: mockFetchFields }),
};

// Formulario mínimo: guarda lo que manda el componente, como hace Formik.
const Harness = ({ initial = EMPTY_ADDRESS, onChange = () => {} }) => {
  const [value, setValue] = useState(initial);
  return (
    <AddressField
      value={value}
      onChange={(address) => {
        setValue(address);
        onChange(address);
      }}
      tourId="client-address"
    />
  );
};

const search = () => screen.getByRole('combobox');

beforeEach(() => {
  mockStatus = 'LOADED';
  mockFetchSuggestions.mockResolvedValue({ suggestions: [{ placePrediction: prediction }] });
  mockFetchFields.mockResolvedValue(undefined);
});

afterEach(() => jest.clearAllMocks());

test('desde la 3.ª letra muestra las sugerencias de Google, solo de Argentina', async () => {
  render(<Harness />);

  fireEvent.change(search(), { target: { value: 'ri' } });
  expect(mockFetchSuggestions).not.toHaveBeenCalled();

  fireEvent.change(search(), { target: { value: 'riva' } });
  expect(await screen.findByRole('option', { name: /Av. Rivadavia 14500/ })).toBeInTheDocument();
  expect(mockFetchSuggestions).toHaveBeenCalledWith(expect.objectContaining({ input: 'riva', includedRegionCodes: ['ar'] }));
});

test('al elegir una sugerencia completa la dirección, muestra el mapa y conserva el piso y la referencia', async () => {
  const onChange = jest.fn();
  render(<Harness onChange={onChange} />);

  fireEvent.change(screen.getByLabelText('Piso o depto'), { target: { value: 'Local 2' } });
  fireEvent.change(screen.getByLabelText('Referencia para la entrega'), { target: { value: 'Portón verde' } });
  fireEvent.change(search(), { target: { value: 'riva' } });
  fireEvent.mouseDown(await screen.findByRole('option', { name: /Av. Rivadavia 14500/ }));

  await waitFor(() => expect(screen.getByTestId('map')).toHaveTextContent('-34.6413,-58.564'));
  expect(mockFetchFields).toHaveBeenCalledWith({ fields: ['id', 'addressComponents', 'formattedAddress', 'location'] });
  expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({
    calle: 'Avenida Rivadavia', numero: '14500', piso_depto: 'Local 2', referencia: 'Portón verde', localidad: 'Ramos Mejía', provincia: 'Buenos Aires', place_id: 'place-1',
  }));
  expect(search()).toHaveValue('Av. Rivadavia 14500, Ramos Mejía, Provincia de Buenos Aires');
  expect(screen.getByLabelText('Localidad')).toHaveValue('Ramos Mejía');
  expect(screen.getByLabelText('Localidad')).toHaveAttribute('readonly');
  expect(document.querySelector('[data-tour="client-address"]')).toHaveAttribute('data-tour-complete', 'true');
});

test('con el teclado se elige con Enter', async () => {
  const onChange = jest.fn();
  render(<Harness onChange={onChange} />);

  fireEvent.change(search(), { target: { value: 'riva' } });
  await screen.findByRole('option', { name: /Av. Rivadavia 14500/ });
  fireEvent.keyDown(search(), { key: 'Enter' });

  await waitFor(() => expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ place_id: 'place-1' })));
});

test('si se cambia el texto después de elegir, la dirección se borra hasta elegir otra', async () => {
  const onChange = jest.fn();
  render(<Harness initial={{ ...EMPTY_ADDRESS, calle: 'Mitre', localidad: 'Morón', provincia: 'Buenos Aires', piso_depto: 'PB', referencia: 'Portón verde', direccion_formateada: 'Mitre, Morón' }} onChange={onChange} />);

  fireEvent.change(search(), { target: { value: 'Mitre, Moró' } });

  expect(onChange).toHaveBeenCalledWith({ ...EMPTY_ADDRESS, piso_depto: 'PB', referencia: 'Portón verde' });
});

test('sin dirección, el mapa ya se ve (sin pin) y avisa que el pin aparece al elegir', () => {
  render(<Harness />);

  expect(screen.getByTestId('map')).toHaveTextContent('null,null');
  expect(screen.getByText('El pin aparece cuando elegís una dirección.')).toBeInTheDocument();
});

test('una dirección cargada antes, sin ubicación, avisa que hay que buscarla', () => {
  render(<Harness initial={{ ...EMPTY_ADDRESS, calle: 'Mitre 100', localidad: 'Morón', provincia: 'Buenos Aires', direccion_formateada: 'Mitre 100, Morón, Buenos Aires' }} />);

  expect(search()).toHaveValue('Mitre 100, Morón, Buenos Aires');
  expect(screen.getByText(/Esta dirección no tiene ubicación/)).toBeInTheDocument();
});

test('"Cargala a mano" habilita las partes y quita los datos de Google', async () => {
  const onChange = jest.fn();
  render(<Harness onChange={onChange} />);
  fireEvent.change(search(), { target: { value: 'riva' } });
  fireEvent.mouseDown(await screen.findByRole('option', { name: /Av. Rivadavia 14500/ }));
  await waitFor(() => expect(screen.getByTestId('map')).toHaveTextContent('-34.6413,-58.564'));

  fireEvent.click(screen.getByRole('button', { name: /Cargala a mano/ }));

  expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({
    calle: 'Avenida Rivadavia 14500', numero: '', localidad: 'Ramos Mejía', place_id: null, latitud: null, direccion_formateada: '',
  }));
  expect(screen.getByPlaceholderText('Calle y número')).toHaveValue('Avenida Rivadavia 14500');
  expect(screen.getByLabelText(/^Localidad/)).not.toHaveAttribute('readonly');
  expect(screen.getByRole('button', { name: 'Buscar con Google' })).toBeInTheDocument();
});

test('si Google no responde, pasa a carga manual y lo avisa', async () => {
  jest.spyOn(console, 'error').mockImplementation(() => {});
  mockFetchSuggestions.mockRejectedValue(new Error('offline'));
  render(<Harness />);

  fireEvent.change(search(), { target: { value: 'riva' } });

  expect(await screen.findByText(/Google no responde/)).toBeInTheDocument();
  expect(screen.getByPlaceholderText('Calle y número')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: /Cargala a mano/ })).toBeNull();
  console.error.mockRestore();
});

test('si la API key es rechazada, también pasa a carga manual', () => {
  mockStatus = 'AUTH_FAILURE';
  render(<Harness />);

  expect(screen.getByText(/Google no responde/)).toBeInTheDocument();
  expect(screen.queryByRole('combobox')).toBeNull();
});

test('el piso o depto tiene un largo corto y la referencia avisa que no sale en la factura', () => {
  render(<Harness />);

  expect(screen.getByLabelText('Piso o depto')).toHaveAttribute('maxLength', '20');
  expect(screen.getByLabelText('Referencia para la entrega')).toHaveAccessibleDescription('No sale en la factura ni en el remito.');
});
