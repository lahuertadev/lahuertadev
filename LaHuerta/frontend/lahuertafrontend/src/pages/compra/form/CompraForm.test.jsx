import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import CompraForm from './CompraForm';
import { ToastProvider } from '../../../context/ToastContext';
import { buyUrl } from '../../../constants/urls';

jest.mock('axios', () => ({ get: jest.fn(), put: jest.fn(), post: jest.fn() }));
jest.mock('../../../components/DatePicker', () => () => <span />);

const CANCELLED_BUY = {
  id: 12,
  fecha: '2026-10-22',
  importe: '1000.00',
  senia: '0.00',
  proveedor: { id: 7, nombre: 'Ricardo' },
  items: [],
  estado_compra: 'ANULADA',
};

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
});
afterEach(() => jest.clearAllMocks());

test('una compra anulada no se puede editar: avisa y ofrece volver al detalle', async () => {
  axios.get.mockImplementation((url) => Promise.resolve({ data: url === `${buyUrl}12/` ? CANCELLED_BUY : [] }));
  render(
    <ToastProvider>
      <MemoryRouter initialEntries={['/buy/edit/12']}>
        <Routes>
          <Route path="/buy/edit/:id" element={<CompraForm />} />
          <Route path="/buy/detail/:id" element={<div>Detalle de la compra</div>} />
        </Routes>
      </MemoryRouter>
    </ToastProvider>
  );

  expect(await screen.findByText(/Esta compra está anulada/)).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: /Confirmar/ })).toBeNull();

  fireEvent.click(screen.getByRole('button', { name: /Volver/ }));
  expect(screen.getByText('Detalle de la compra')).toBeInTheDocument();
});

const TOTAL_ONLY_BUY = {
  id: 15,
  fecha: '2026-12-10',
  importe: '2000000.00',
  senia: '0.00',
  proveedor: { id: 7, nombre: 'Juan', puesto: 26, cuenta_corriente: '3500000.00', contactos: [] },
  items: [],
  estado_compra: 'VIGENTE',
};

const renderEdit = (buy) => {
  axios.get.mockImplementation((url) => Promise.resolve({ data: url === `${buyUrl}${buy.id}/` ? buy : [] }));
  render(
    <ToastProvider>
      <MemoryRouter initialEntries={[`/buy/edit/${buy.id}`]}>
        <Routes>
          <Route path="/buy/edit/:id" element={<CompraForm />} />
          <Route path="/buy" element={<div>Listado de compras</div>} />
        </Routes>
      </MemoryRouter>
    </ToastProvider>
  );
};

test('una compra cargada solo con el total se edita con su importe y se guarda sin productos', async () => {
  axios.put.mockResolvedValue({ data: {} });
  renderEdit(TOTAL_ONLY_BUY);

  expect(await screen.findByDisplayValue('2.000.000,00')).toBeInTheDocument();
  expect(screen.getByRole('checkbox', { name: '¿Cargar detalle de productos?' })).not.toBeChecked();
  expect(screen.queryByText('Productos')).toBeNull();

  fireEvent.click(screen.getByRole('button', { name: 'Confirmar' }));

  expect(await screen.findByText('Listado de compras')).toBeInTheDocument();
  expect(axios.put).toHaveBeenCalledWith(`${buyUrl}15/`, {
    proveedor: 7, senia: 0, importe: 2000000, fecha: '2026-12-10',
  });
});

test('una compra con productos se edita con el detalle activado', async () => {
  renderEdit({
    ...TOTAL_ONLY_BUY,
    importe: '1000.00',
    items: [{ producto: { id: 1, descripcion: 'Tomate' }, cantidad_producto: 2, tipo_venta: null, precio_bulto: '500.00' }],
  });

  expect(await screen.findByText('Productos')).toBeInTheDocument();
  expect(screen.getByRole('checkbox', { name: '¿Cargar detalle de productos?' })).toBeChecked();
});
