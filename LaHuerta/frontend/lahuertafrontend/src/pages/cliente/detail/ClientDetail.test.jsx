import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import ClientDetail from './ClientDetail';

jest.mock('axios', () => ({ get: jest.fn(), delete: jest.fn() }));
const mockNavigate = jest.fn();
jest.mock('react-router-dom', () => ({ ...jest.requireActual('react-router-dom'), useNavigate: () => mockNavigate }));
jest.mock('../../../context/ToastContext', () => ({ useToast: () => ({ showToast: jest.fn() }) }));

// jsdom no implementa matchMedia (lo usan useMediaQuery y SpotlightButton).
beforeAll(() => {
  window.matchMedia = (query) => ({
    matches: false, media: query, addListener: jest.fn(), removeListener: jest.fn(), addEventListener: jest.fn(), removeEventListener: jest.fn(),
  });
});

const address = (overrides = {}) => ({
  id: 1,
  calle: 'Mitre',
  numero: '100',
  piso_depto: null,
  referencia: null,
  localidad: 'Ramos Mejía',
  partido: 'La Matanza',
  provincia: 'Buenos Aires',
  codigo_postal: null,
  direccion_formateada: 'Mitre 100, Ramos Mejía, La Matanza, Buenos Aires',
  place_id: null,
  latitud: null,
  longitud: null,
  ...overrides,
});

const client = (overrides = {}) => ({
  id: 7,
  cuit: '20123456789',
  razon_social: 'Cliente Test S.A.',
  direccion: address(),
  condicion_IVA: { id: 1, descripcion: 'RI' },
  lista_precios: null,
  contactos: [{ id: 1, numero: '1122334455', descripcion: null, email: null }],
  fecha_inicio_ventas: '2024-01-01',
  estado: true,
  cuenta_corriente: '0.00',
  direccion_entrega: null,
  ...overrides,
});

const renderDetail = (data) => {
  axios.get.mockResolvedValue({ data });
  render(
    <MemoryRouter initialEntries={['/client/detail/7']}>
      <Routes>
        <Route path="/client/detail/:id" element={<ClientDetail />} />
      </Routes>
    </MemoryRouter>
  );
};

test('sin dirección de entrega muestra "Igual a la de facturación"', async () => {
  renderDetail(client());

  expect(await screen.findByRole('heading', { level: 3, name: 'Facturación' })).toBeInTheDocument();
  expect(screen.getByRole('heading', { level: 2, name: 'Dirección' })).toBeInTheDocument();
  expect(screen.getByText('Igual a la de facturación')).toBeInTheDocument();
});

test('con dirección de entrega muestra su dirección, piso, referencia y localidad', async () => {
  renderDetail(client({
    direccion_entrega: address({
      id: 2, calle: 'Thames', numero: '500', piso_depto: 'Local 2', referencia: 'Portón verde', localidad: 'Palermo', partido: 'Comuna 14',
      provincia: 'Ciudad Autónoma de Buenos Aires', direccion_formateada: 'Thames 500, Palermo, Ciudad Autónoma de Buenos Aires',
    }),
  }));

  expect(await screen.findByText('Thames 500, Palermo, Ciudad Autónoma de Buenos Aires')).toBeInTheDocument();
  expect(screen.getByText('Local 2')).toBeInTheDocument();
  expect(screen.getByText('Portón verde')).toBeInTheDocument();
  expect(screen.getByText('Comuna 14')).toBeInTheDocument();
  expect(screen.queryByText('Igual a la de facturación')).toBeNull();
});

test('una dirección sin ubicación lo avisa en el lugar del mapa y tiene el link a Google Maps', async () => {
  renderDetail(client());

  expect(await screen.findByText('Sin ubicación en el mapa.')).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Ver en Google Maps' })).toHaveAttribute(
    'href',
    expect.stringContaining('query=Mitre%20100%2C%20Ramos%20Mej%C3%ADa'),
  );
});

test('con ubicación, el link a Google Maps usa las coordenadas', async () => {
  renderDetail(client({ direccion: address({ latitud: '-34.641300', longitud: '-58.564000', place_id: 'abc' }) }));

  expect(await screen.findByRole('link', { name: 'Ver en Google Maps' })).toHaveAttribute(
    'href',
    'https://www.google.com/maps/search/?api=1&query=-34.641300%2C-58.564000&query_place_id=abc',
  );
});

test('"Editar cliente" lleva al formulario de edición', async () => {
  renderDetail(client());

  fireEvent.click(await screen.findByRole('button', { name: /Editar cliente/ }));

  expect(mockNavigate).toHaveBeenCalledWith('/client/edit/7');
});

test('en desktop no muestra Eliminar ni Cancelar: se elimina desde el listado y se sale con Volver', async () => {
  renderDetail(client());

  await screen.findByRole('button', { name: /Editar cliente/ });
  expect(screen.queryByRole('button', { name: /Eliminar/ })).toBeNull();
  expect(screen.queryByRole('button', { name: /Cancelar/ })).toBeNull();
});

test('muestra todos los contactos y los datos vacíos con "—"', async () => {
  renderDetail(client({
    contactos: [
      { id: 1, numero: '1122334455', descripcion: null, email: null },
      { id: 2, numero: '1166667777', descripcion: 'Pagos', email: 'pagos@cliente.com' },
    ],
  }));

  expect(await screen.findByText('11-2233-4455')).toBeInTheDocument();
  expect(screen.getByText('11-6666-7777')).toBeInTheDocument();
  expect(screen.getByText('Pagos')).toBeInTheDocument();
  expect(screen.getByText('pagos@cliente.com')).toBeInTheDocument();
  // Descripción y email vacíos del primer contacto (los otros "—" son el nombre de fantasía y datos de la dirección).
  const emptyContactValues = screen.getAllByText('—').filter((element) => element.classList.contains('text-on-surface-muted'));
  expect(emptyContactValues).toHaveLength(2);
});
