import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import ExpenseDetail from './ExpenseDetail';
import { expenseUrl } from '../../../constants/urls';
import { ToastProvider } from '../../../context/ToastContext';

jest.mock('axios', () => ({ get: jest.fn(), delete: jest.fn() }));

const EXPENSE = { id: 7, fecha: '2026-11-12', importe: '1500.00', tipo_gasto: { id: 1, descripcion: 'Transporte' } };

// En mobile el detalle tiene Eliminar (el listado no tiene columna de acciones).
beforeAll(() => {
  window.matchMedia = (query) => ({ matches: true, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});
beforeEach(() => axios.get.mockResolvedValue({ data: EXPENSE }));
afterEach(() => jest.clearAllMocks());

const renderDetail = async () => {
  render(
    <ToastProvider>
      <MemoryRouter initialEntries={['/expense/detail/7']}>
        <Routes>
          <Route path="/expense/detail/:id" element={<ExpenseDetail />} />
          <Route path="/expense" element={<p>Listado de gastos</p>} />
        </Routes>
      </MemoryRouter>
    </ToastProvider>,
  );
  await screen.findByText('Datos del Gasto');
};

const openDeleteDialog = async () => {
  fireEvent.click(screen.getByRole('button', { name: /^Eliminar$/ }));
  return screen.findByRole('dialog');
};

test('el diálogo de eliminar es el mismo que el del listado', async () => {
  await renderDetail();

  const dialog = await openDeleteDialog();

  expect(dialog).toHaveTextContent('Vas a eliminar el gasto de Transporte del 12-11-2026 por $1.500,00. No se puede deshacer.');
  expect(within(dialog).getByRole('button', { name: 'Eliminar gasto' })).toBeInTheDocument();
});

test('al eliminar vuelve al listado con un toast', async () => {
  axios.delete.mockResolvedValue({});
  await renderDetail();

  const dialog = await openDeleteDialog();
  fireEvent.click(within(dialog).getByRole('button', { name: 'Eliminar gasto' }));

  await waitFor(() => expect(axios.delete).toHaveBeenCalledWith(`${expenseUrl}7/`));
  expect(await screen.findByText('Listado de gastos')).toBeInTheDocument();
  expect(screen.getByText('El gasto se eliminó correctamente.')).toBeInTheDocument();
});

test('si el backend falla, muestra el error y se queda en el detalle', async () => {
  axios.delete.mockRejectedValue({ response: { status: 500, data: { error: 'Ocurrió un error inesperado' } } });
  await renderDetail();

  const dialog = await openDeleteDialog();
  fireEvent.click(within(dialog).getByRole('button', { name: 'Eliminar gasto' }));

  expect(await screen.findByText('Ocurrió un error inesperado')).toBeInTheDocument();
  expect(screen.getByText('Datos del Gasto')).toBeInTheDocument();
});
