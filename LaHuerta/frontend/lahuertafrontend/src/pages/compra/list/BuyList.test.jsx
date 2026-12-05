import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios from 'axios';
import BuyList from '.';
import { ToastProvider } from '../../../context/ToastContext';
import { buyUrl } from '../../../constants/urls';

jest.mock('axios', () => ({ get: jest.fn(), post: jest.fn() }));
jest.mock('../../../components/DatePicker', () => ({ label }) => <span>{label}</span>);

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});
beforeEach(() => axios.get.mockResolvedValue({ data: [] }));
afterEach(() => jest.clearAllMocks());

test('el filtro Proveedor acepta el nombre o el puesto y lo manda al backend', async () => {
  render(<ToastProvider><MemoryRouter><BuyList /></MemoryRouter></ToastProvider>);
  await screen.findByText('Listado de Compras');

  const input = screen.getByLabelText('Proveedor (puesto o nombre)');
  expect(input).toHaveAttribute('type', 'text');
  fireEvent.change(input, { target: { value: 'Salvita' } });
  expect(input).toHaveValue('Salvita');
  fireEvent.click(screen.getByRole('button', { name: 'Aplicar Filtros' }));

  await waitFor(() => expect(axios.get).toHaveBeenLastCalledWith(`${buyUrl}?supplier=Salvita`));
});

test('los importes del filtro se ven con separador de miles y van sin formato al backend', async () => {
  render(<ToastProvider><MemoryRouter><BuyList /></MemoryRouter></ToastProvider>);
  await screen.findByText('Listado de Compras');

  const minAmount = screen.getByLabelText('Importe mín.');
  fireEvent.change(minAmount, { target: { value: '1500000,5' } });
  expect(minAmount).toHaveValue('1.500.000,5');
  fireEvent.click(screen.getByRole('button', { name: 'Aplicar Filtros' }));

  await waitFor(() => expect(axios.get).toHaveBeenLastCalledWith(`${buyUrl}?importe_min=1500000.5`));
});

const ROW = {
  id: 62, fecha: '2026-11-01', importe: '300000.00', senia: '0.00', proveedor: { nombre: 'Migogus' },
  payment_status: 'PARCIAL', outstanding_balance: '100000.00', estado_compra: 'VIGENTE',
  current_payments: [{ id: 9, importe_aplicado: '200000.00' }],
};

test('anular desde el listado explica la anulación y pide el motivo', async () => {
  axios.get.mockResolvedValue({ data: [ROW] });
  render(<ToastProvider><MemoryRouter><BuyList /></MemoryRouter></ToastProvider>);
  await screen.findByText('00000062');

  fireEvent.click(screen.getByRole('button', { name: 'Anular' }));

  const dialog = screen.getByRole('dialog');
  expect(within(dialog).getByText('Migogus')).toBeInTheDocument();
  expect(within(dialog).getByText(/La deuda con el proveedor baja \$\s?300\.000/)).toBeInTheDocument();
  // Sin seña no se menciona.
  expect(within(dialog).getByText(/Vas a anular la compra/)).not.toHaveTextContent(/seña/);
  expect(within(dialog).getByText(/El pago N° 00000009 deja de aplicarle \$\s?200\.000,00/)).toBeInTheDocument();
  expect(within(dialog).getByLabelText(/Motivo de la anulación/)).toBeInTheDocument();
  expect(within(dialog).getByRole('button', { name: 'Anular compra' })).toBeDisabled();
});

test('al anular manda el motivo al backend', async () => {
  axios.get.mockResolvedValue({ data: [ROW] });
  axios.post.mockResolvedValue({ data: {} });
  render(<ToastProvider><MemoryRouter><BuyList /></MemoryRouter></ToastProvider>);
  await screen.findByText('00000062');

  fireEvent.click(screen.getByRole('button', { name: 'Anular' }));
  const dialog = screen.getByRole('dialog');
  fireEvent.change(within(dialog).getByLabelText(/Motivo de la anulación/), { target: { value: 'Se cargó dos veces' } });
  fireEvent.click(within(dialog).getByRole('button', { name: 'Anular compra' }));

  await waitFor(() => expect(axios.post).toHaveBeenCalledWith(`${buyUrl}62/cancel/`, { motivo: 'Se cargó dos veces' }));
  expect(await screen.findByText('La compra se anuló correctamente.')).toBeInTheDocument();
});

test('una compra anulada muestra "Anulada" y no se puede editar ni volver a anular', async () => {
  axios.get.mockResolvedValue({ data: [{ ...ROW, estado_compra: 'ANULADA', outstanding_balance: '0.00' }] });
  render(<ToastProvider><MemoryRouter><BuyList /></MemoryRouter></ToastProvider>);
  await screen.findByText('00000062');

  expect(screen.getByText('Anulada')).toBeInTheDocument();
  // Editar y Anular quedan grisados en la columna Acción: solo el Detalle se puede usar.
  const cell = document.querySelector('[data-id="62"] [data-field="actions"]');
  expect(cell.querySelectorAll('button:disabled')).toHaveLength(2);
  expect(cell.querySelector('[data-tour="grid-edit"]')).toBeNull();
  expect(cell.querySelector('[data-tour="grid-delete"]')).toBeNull();
});

test('entra en Vigentes (sin filtro) y las solapas filtran por estado de pago o anuladas', async () => {
  render(<ToastProvider><MemoryRouter><BuyList /></MemoryRouter></ToastProvider>);
  await screen.findByText('Listado de Compras');

  expect(screen.getByRole('tab', { name: 'Vigentes' })).toHaveAttribute('aria-selected', 'true');
  expect(axios.get).toHaveBeenLastCalledWith(buyUrl);

  fireEvent.click(screen.getByRole('tab', { name: 'Por pagar' }));
  await waitFor(() => expect(axios.get).toHaveBeenLastCalledWith(`${buyUrl}?payment_status=por_pagar`));

  fireEvent.click(screen.getByRole('tab', { name: 'Abonadas' }));
  await waitFor(() => expect(axios.get).toHaveBeenLastCalledWith(`${buyUrl}?payment_status=abonadas`));

  fireEvent.click(screen.getByRole('tab', { name: 'Anuladas' }));
  await waitFor(() => expect(axios.get).toHaveBeenLastCalledWith(`${buyUrl}?payment_status=anuladas`));
});
