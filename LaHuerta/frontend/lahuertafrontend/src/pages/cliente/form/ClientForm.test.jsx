import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import ClientForm from './ClientForm';
import { clientUrl } from '../../../constants/urls';

jest.mock('axios', () => ({ get: jest.fn(), post: jest.fn(), put: jest.fn() }));
jest.mock('../../../context/ToastContext', () => ({ useToast: () => ({ showToast: jest.fn() }) }));
// El selector de fecha de MUI no aporta a estos tests: un input simple con el mismo contrato.
jest.mock('../../../components/DatePicker', () => ({ value, onChange, required }) => (
  <input aria-label="Fecha de inicio" aria-required={required || undefined} value={value || ''} onChange={(e) => onChange(e.target.value)} />
));

// jsdom no implementa matchMedia (lo usa useSpotlight de SpotlightButton).
beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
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
  nombre_fantasia: null,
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

const mockGet = (clientData) => {
  axios.get.mockImplementation((url) => {
    if (url === `${clientUrl}7/`) return Promise.resolve({ data: clientData });
    return Promise.resolve({ data: [] });
  });
};

const renderForm = (path = '/client/create') =>
  render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/client/create" element={<ClientForm />} />
        <Route path="/client/edit/:id" element={<ClientForm />} />
        <Route path="/client" element={<div>Listado</div>} />
      </Routes>
    </MemoryRouter>
  );

const tour = (name) => document.querySelector(`[data-tour="${name}"]`);
const deliverySwitch = () => screen.getByLabelText('¿Se entrega en otra dirección?');
const saveButton = () => screen.getByRole('button', { name: 'Guardar cambios' });
// Campos de una dirección (sin API key de Google, en los tests la dirección se carga a mano).
const addressInput = (tourName, label) => within(tour(tourName)).getByLabelText(label);

afterEach(() => jest.clearAllMocks());

test('la sección Dirección agrupa la de facturación y la de entrega arranca en No, sin campos', async () => {
  mockGet(client());
  renderForm();

  expect(await screen.findByRole('heading', { level: 3, name: 'Facturación' })).toBeInTheDocument();
  expect(screen.getByRole('heading', { level: 2, name: 'Dirección' })).toBeInTheDocument();
  expect(deliverySwitch()).not.toBeChecked();
  expect(tour('client-address')).not.toBeNull();
  expect(tour('client-delivery-address')).toBeNull();
});

test('con Sí aparece la dirección de entrega; con No se oculta', async () => {
  mockGet(client());
  renderForm();
  await screen.findByRole('heading', { level: 3, name: 'Facturación' });

  fireEvent.click(deliverySwitch());
  expect(tour('client-delivery-address')).not.toBeNull();
  expect(screen.getByRole('heading', { level: 3, name: 'Entrega' })).toBeInTheDocument();

  fireEvent.click(deliverySwitch());
  expect(tour('client-delivery-address')).toBeNull();
});

test('al editar, carga las dos direcciones del cliente', async () => {
  mockGet(client({
    direccion_entrega: address({ id: 2, calle: 'Thames', numero: '500', piso_depto: 'Local 2', localidad: 'Palermo', partido: null }),
  }));
  renderForm('/client/edit/7');

  await waitFor(() => expect(deliverySwitch()).toBeChecked());
  expect(addressInput('client-address', /^Dirección/)).toHaveValue('Mitre 100');
  expect(addressInput('client-address', /^Localidad/)).toHaveValue('Ramos Mejía');
  expect(addressInput('client-delivery-address', /^Dirección de entrega/)).toHaveValue('Thames 500');
  expect(addressInput('client-delivery-address', 'Piso o depto')).toHaveValue('Local 2');
  expect(addressInput('client-delivery-address', /^Localidad/)).toHaveValue('Palermo');
});

test('al pasar el interruptor a No y guardar, manda la dirección de entrega en null', async () => {
  mockGet(client({ direccion_entrega: address({ id: 2, calle: 'Thames', numero: '500', localidad: 'Palermo' }) }));
  axios.put.mockResolvedValue({ data: { id: 7 } });
  renderForm('/client/edit/7');
  await waitFor(() => expect(deliverySwitch()).toBeChecked());

  fireEvent.click(deliverySwitch());
  fireEvent.click(saveButton());

  await waitFor(() => expect(axios.put).toHaveBeenCalled());
  const payload = axios.put.mock.calls[0][1];
  expect(payload.direccion_entrega).toBeNull();
  expect(payload.direccion).toMatchObject({ calle: 'Mitre', numero: '100', localidad: 'Ramos Mejía', provincia: 'Buenos Aires' });
});

test('una dirección sin modificar se manda igual, con su dirección formateada', async () => {
  mockGet(client());
  axios.put.mockResolvedValue({ data: { id: 7 } });
  renderForm('/client/edit/7');
  await waitFor(() => expect(addressInput('client-address', /^Localidad/)).toHaveValue('Ramos Mejía'));

  fireEvent.click(saveButton());

  await waitFor(() => expect(axios.put).toHaveBeenCalled());
  expect(axios.put.mock.calls[0][1].direccion).toEqual({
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
  });
});

test('con Sí, no deja guardar hasta cargar calle, localidad y provincia de entrega, y las manda', async () => {
  mockGet(client());
  axios.put.mockResolvedValue({ data: { id: 7 } });
  renderForm('/client/edit/7');
  await waitFor(() => expect(addressInput('client-address', /^Localidad/)).toHaveValue('Ramos Mejía'));

  fireEvent.click(deliverySwitch());
  expect(saveButton()).toBeDisabled();

  fireEvent.change(addressInput('client-delivery-address', /^Dirección de entrega/), { target: { value: 'Thames 500' } });
  fireEvent.change(addressInput('client-delivery-address', /^Localidad/), { target: { value: 'Palermo' } });
  expect(saveButton()).toBeDisabled();
  fireEvent.change(addressInput('client-delivery-address', /^Provincia/), { target: { value: 'Ciudad Autónoma de Buenos Aires' } });

  await waitFor(() => expect(saveButton()).not.toBeDisabled());
  fireEvent.click(saveButton());

  await waitFor(() => expect(axios.put).toHaveBeenCalled());
  expect(axios.put.mock.calls[0][1].direccion_entrega).toMatchObject({
    calle: 'Thames 500',
    numero: null,
    localidad: 'Palermo',
    provincia: 'Ciudad Autónoma de Buenos Aires',
    // A mano: sin datos de Google; el backend arma la dirección formateada.
    direccion_formateada: '',
    place_id: null,
    latitud: null,
  });
});

test('si el backend rechaza la dirección, muestra su error debajo del campo', async () => {
  mockGet(client());
  axios.put.mockRejectedValue({ response: { data: { direccion: { calle: ['La calle es obligatoria.'] } } } });
  renderForm('/client/edit/7');
  await waitFor(() => expect(addressInput('client-address', /^Localidad/)).toHaveValue('Ramos Mejía'));

  fireEvent.click(saveButton());

  expect(await within(tour('client-address')).findByText('La calle es obligatoria.')).toBeInTheDocument();
});

test('el tutorial da la dirección por completa cuando tiene calle, localidad y provincia', async () => {
  mockGet(client());
  renderForm();
  await screen.findByRole('heading', { level: 3, name: 'Facturación' });

  expect(tour('client-address')).toHaveAttribute('data-tour-complete', 'false');
  fireEvent.change(addressInput('client-address', /^Dirección/), { target: { value: 'Mitre 100' } });
  fireEvent.change(addressInput('client-address', /^Localidad/), { target: { value: 'Ramos Mejía' } });
  fireEvent.change(addressInput('client-address', /^Provincia/), { target: { value: 'Buenos Aires' } });
  expect(tour('client-address')).toHaveAttribute('data-tour-complete', 'true');
});

// ── Contactos ────────────────────────────────────────────────────────────────

const phoneInputs = () => screen.getAllByLabelText(/^Teléfono del contacto/);
const removeButtons = () => screen.getAllByRole('button', { name: /^Eliminar contacto/ });

test('con un solo contacto no se puede eliminar; con dos, sí', async () => {
  mockGet(client());
  renderForm('/client/edit/7');
  await waitFor(() => expect(phoneInputs()[0]).toHaveValue('11-2233-4455'));

  removeButtons().forEach((button) => expect(button).toBeDisabled());

  fireEvent.click(screen.getByRole('button', { name: /Agregar contacto/ }));
  expect(phoneInputs()).toHaveLength(2);
  removeButtons().forEach((button) => expect(button).not.toBeDisabled());
});

test('sin teléfono en un contacto no deja guardar', async () => {
  mockGet(client());
  renderForm('/client/edit/7');
  await waitFor(() => expect(phoneInputs()[0]).toHaveValue('11-2233-4455'));

  fireEvent.click(screen.getByRole('button', { name: /Agregar contacto/ }));

  await waitFor(() => expect(saveButton()).toBeDisabled());
  fireEvent.change(phoneInputs()[1], { target: { value: '11-6666-7777' } });
  await waitFor(() => expect(saveButton()).not.toBeDisabled());
});

test('al guardar manda los contactos: el existente con id, el nuevo sin id y los vacíos en null', async () => {
  mockGet(client({
    contactos: [
      { id: 1, numero: '1122334455', descripcion: null, email: null },
      { id: 2, numero: '1100000000', descripcion: 'Viejo', email: null },
    ],
  }));
  axios.put.mockResolvedValue({ data: { id: 7 } });
  renderForm('/client/edit/7');
  await waitFor(() => expect(phoneInputs()).toHaveLength(2));

  fireEvent.change(screen.getByLabelText('Descripción del contacto 1'), { target: { value: 'Compras' } });
  fireEvent.click(removeButtons()[2]); // los dos primeros son los de mobile y desktop del contacto 1
  fireEvent.click(screen.getByRole('button', { name: /Agregar contacto/ }));
  fireEvent.change(phoneInputs()[1], { target: { value: '1177778888' } });
  fireEvent.change(screen.getByLabelText('Email del contacto 2'), { target: { value: 'pagos@cliente.com' } });

  await waitFor(() => expect(saveButton()).not.toBeDisabled());
  fireEvent.click(saveButton());

  await waitFor(() => expect(axios.put).toHaveBeenCalled());
  expect(axios.put.mock.calls[0][1].contactos).toEqual([
    { id: 1, numero: '1122334455', descripcion: 'Compras', email: null },
    { numero: '1177778888', descripcion: null, email: 'pagos@cliente.com' },
  ]);
});

test('los campos obligatorios llevan aria-required y los opcionales no', async () => {
  mockGet(client());
  renderForm();
  await screen.findByRole('heading', { level: 3, name: 'Facturación' });

  ['client-cuit', 'client-business-name', 'client-address', 'client-iva-condition', 'client-price-list-select', 'client-sales-start'].forEach((name) => {
    expect(tour(name).querySelector('input, select')).toHaveAttribute('aria-required', 'true');
  });
  expect(phoneInputs()[0]).toHaveAttribute('aria-required', 'true');
  expect(addressInput('client-address', /^Localidad/)).toHaveAttribute('aria-required', 'true');
  expect(addressInput('client-address', 'Partido')).not.toHaveAttribute('aria-required');
  expect(addressInput('client-address', 'Piso o depto')).not.toHaveAttribute('aria-required');
  expect(screen.getByPlaceholderText('Nombre comercial')).not.toHaveAttribute('aria-required');
});

test('el primer teléfono mantiene el data-tour del tutorial', async () => {
  mockGet(client());
  renderForm();
  await screen.findByRole('heading', { level: 3, name: 'Facturación' });

  expect(tour('client-phone').querySelector('input')).toBe(phoneInputs()[0]);
  expect(tour('client-contact-add')).not.toBeNull();
});
