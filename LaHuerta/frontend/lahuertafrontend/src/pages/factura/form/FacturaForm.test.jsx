import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import FacturaForm from './FacturaForm';
import { ToastProvider } from '../../../context/ToastContext';
import { billTypeUrl, billUrl, clientUrl, productUrl, saleTypeUrl } from '../../../constants/urls';

// El primer render del formulario (MUI) es lento en el contenedor.
jest.setTimeout(20000);

jest.mock('axios', () => ({ get: jest.fn(), post: jest.fn(), put: jest.fn() }));
// Los buscadores de MUI no aportan a estos tests: un select de clientes y el nombre del producto elegido.
jest.mock('../../../components/ClientAutocomplete', () => ({ clients, onChange }) => (
  <select aria-label="Cliente" onChange={(e) => onChange(clients.find((c) => String(c.id) === e.target.value) || null)}>
    <option value="">Elegir</option>
    {clients.map((c) => <option key={c.id} value={c.id}>{c.razon_social}</option>)}
  </select>
));
jest.mock('../../../components/ProductAutocomplete', () => ({ value }) => <span>{value?.label || ''}</span>);

const CLIENT = {
  id: 3, cuit: '20111111112', razon_social: 'Verdulería Ana', lista_precios: 2,
  condicion_IVA: { codigo_afip: 1, descripcion: 'Responsable Inscripto' }, direccion: null,
};
const INVOICE_TYPE = { id: 15, descripcion: 'Factura A', abreviatura: 'A', codigo_afip: 1 };
const DELIVERY_NOTE_TYPE = { id: 20, descripcion: 'Remito', abreviatura: 'R', codigo_afip: null };
const PRODUCT = { id: 7, descripcion: 'Pera' };
const SALE_TYPE = { id: 1, descripcion: 'Unidad' };

const deliveryNote = (fields) => ({
  fecha: '2026-12-26', total: '5000.00', numero_comprobante: 4, cae: null, facturado: false,
  cliente: CLIENT, tipo_factura: DELIVERY_NOTE_TYPE, factura_asociada: null,
  items: [{ producto: PRODUCT, cantidad: '5', tipo_venta: SALE_TYPE, precio_aplicado: '1000.00', iva_rate: '10.50' }],
  ...fields,
});
const PENDING_DELIVERY_NOTE = deliveryNote({ id: 30 });
const INVOICED_DELIVERY_NOTE = deliveryNote({ id: 31, numero_comprobante: 3, facturado: true });
const INVOICE = { ...deliveryNote({ id: 32, numero_comprobante: 9 }), tipo_factura: INVOICE_TYPE, cae: '12345678901234' };

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});

beforeEach(() => {
  axios.get.mockImplementation((url) => {
    if (url === clientUrl) return Promise.resolve({ data: [CLIENT] });
    if (url === billTypeUrl) return Promise.resolve({ data: [INVOICE_TYPE, DELIVERY_NOTE_TYPE] });
    if (url === productUrl) return Promise.resolve({ data: [PRODUCT] });
    if (url === saleTypeUrl) return Promise.resolve({ data: [SALE_TYPE] });
    if (url === `${clientUrl}${CLIENT.id}/products-with-prices/`) {
      return Promise.resolve({ data: [{ producto: PRODUCT, tipo_venta: SALE_TYPE, precio: '1200.00' }] });
    }
    if (url === billUrl) return Promise.resolve({ data: [PENDING_DELIVERY_NOTE, INVOICED_DELIVERY_NOTE, INVOICE] });
    return Promise.resolve({ data: [] });
  });
  axios.post.mockResolvedValue({ data: { id: 50, numero_comprobante: 10 } });
});

afterEach(() => jest.clearAllMocks());

const renderForm = () =>
  render(
    <ToastProvider>
      <MemoryRouter initialEntries={['/bill/create']}>
        <Routes>
          <Route path="/bill/create" element={<FacturaForm />} />
          <Route path="/bill/detail/:id" element={<div>Detalle</div>} />
        </Routes>
      </MemoryRouter>
    </ToastProvider>,
  );

const chooseClient = async () => {
  await screen.findByRole('option', { name: CLIENT.razon_social });
  fireEvent.change(screen.getByLabelText('Cliente'), { target: { value: String(CLIENT.id) } });
};

const deliveryNoteSelect = () => screen.findByLabelText('Remito a facturar');

test('la factura ofrece solo los remitos del cliente que no están facturados', async () => {
  renderForm();
  await chooseClient();

  const select = await deliveryNoteSelect();
  await within(select).findByRole('option', { name: /Remito N°4/ });
  expect(within(select).getByRole('option', { name: 'Sin remito' })).toBeInTheDocument();
  expect(within(select).queryByRole('option', { name: /Remito N°3/ })).not.toBeInTheDocument();
  expect(within(select).queryByRole('option', { name: /Factura A/ })).not.toBeInTheDocument();
});

test('al elegir el remito se cargan sus productos al precio de la lista y se envía asociado', async () => {
  renderForm();
  await chooseClient();

  const select = await deliveryNoteSelect();
  await within(select).findByRole('option', { name: /Remito N°4/ });
  fireEvent.change(select, { target: { value: String(PENDING_DELIVERY_NOTE.id) } });

  expect(await screen.findByText('Pera')).toBeInTheDocument();
  // Precio de la lista (1.200), no el del remito (1.000).
  expect(screen.getAllByText(/1\.200,00/).length).toBeGreaterThan(0);
  expect(screen.queryByText(/1\.000,00/)).not.toBeInTheDocument();
  expect(screen.getByText(/reemplaza al remito en la cuenta corriente/)).toBeInTheDocument();

  fireEvent.click(screen.getAllByRole('button', { name: 'Confirmar' })[0]);

  await waitFor(() => expect(axios.post).toHaveBeenCalled());
  const [, payload] = axios.post.mock.calls[0];
  expect(payload.tipo_factura).toBe(INVOICE_TYPE.id);
  expect(payload.factura_asociada).toBe(PENDING_DELIVERY_NOTE.id);
  expect(payload.items).toEqual([{ producto: PRODUCT.id, cantidad: '5', tipo_venta: SALE_TYPE.id, iva_rate: '10.5' }]);
});

test('el remito no ofrece remito a facturar', async () => {
  renderForm();
  await chooseClient();
  await deliveryNoteSelect();

  const typeInput = screen.getByPlaceholderText('Buscar tipo de facturación...');
  fireEvent.mouseDown(typeInput);
  fireEvent.click(await screen.findByRole('option', { name: 'Remito' }));

  await waitFor(() => expect(screen.queryByLabelText('Remito a facturar')).not.toBeInTheDocument());
});

test('al editar un remito el tipo no se puede cambiar', async () => {
  const defaultGet = axios.get.getMockImplementation();
  axios.get.mockImplementation((url) => (
    url === `${billUrl}${PENDING_DELIVERY_NOTE.id}/` ? Promise.resolve({ data: PENDING_DELIVERY_NOTE }) : defaultGet(url)
  ));
  render(
    <ToastProvider>
      <MemoryRouter initialEntries={[`/bill/edit/${PENDING_DELIVERY_NOTE.id}`]}>
        <Routes>
          <Route path="/bill/edit/:id" element={<FacturaForm />} />
        </Routes>
      </MemoryRouter>
    </ToastProvider>,
  );

  const typeInput = screen.getByPlaceholderText('Buscar tipo de facturación...');
  await waitFor(() => expect(typeInput).toHaveValue('Remito'));
  expect(typeInput).toBeDisabled();
  expect(screen.getByText(/El tipo no se puede cambiar/)).toBeInTheDocument();
});

test('el precio de la lista con fracción se muestra redondeado para arriba a la centena', async () => {
  const defaultGet = axios.get.getMockImplementation();
  axios.get.mockImplementation((url) => (
    url === `${clientUrl}${CLIENT.id}/products-with-prices/`
      ? Promise.resolve({ data: [{ producto: PRODUCT, tipo_venta: SALE_TYPE, precio: '1250.00' }] })
      : defaultGet(url)
  ));
  renderForm();
  await chooseClient();

  const select = await deliveryNoteSelect();
  await within(select).findByRole('option', { name: /Remito N°4/ });
  fireEvent.change(select, { target: { value: String(PENDING_DELIVERY_NOTE.id) } });

  expect(await screen.findByText('Pera')).toBeInTheDocument();
  expect(screen.getAllByText(/1\.300,00/).length).toBeGreaterThan(0);
  expect(screen.queryByText(/1\.250,00/)).not.toBeInTheDocument();
});
