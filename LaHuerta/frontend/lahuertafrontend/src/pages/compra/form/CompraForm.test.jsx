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
