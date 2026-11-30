import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios from 'axios';
import ExpensesList from '.';
import { ToastProvider } from '../../../context/ToastContext';

jest.mock('axios', () => ({ get: jest.fn(), delete: jest.fn() }));

const EXPENSES = [{ id: 7, fecha: '2026-11-12', importe: '1500.00', tipo_gasto: { id: 1, descripcion: 'Transporte' } }];

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});
beforeEach(() => axios.get.mockResolvedValue({ data: EXPENSES }));
afterEach(() => jest.clearAllMocks());

const renderList = async () => {
  render(<ToastProvider><MemoryRouter><ExpensesList /></MemoryRouter></ToastProvider>);
  await waitFor(() => expect(document.querySelector('[data-id="7"]')).not.toBeNull());
};

test('Detalle, Editar y Eliminar van juntos en la columna Acción', async () => {
  await renderList();

  expect(screen.getByText('Acción')).toBeInTheDocument();
  const actions = document.querySelector('[data-id="7"] [data-field="actions"]');
  expect(actions.querySelector('[data-tour="grid-detail"]')).not.toBeNull();
  expect(actions.querySelector('[data-tour="grid-edit"]')).not.toBeNull();
  expect(actions.querySelector('[data-tour="grid-delete"]')).not.toBeNull();
});

test('el diálogo de eliminar dice qué gasto se elimina, el botón dice la acción y muestra el toast', async () => {
  axios.delete.mockResolvedValue({});
  await renderList();

  fireEvent.click(document.querySelector('[data-id="7"] [data-tour="grid-delete"]'));

  const dialog = await screen.findByRole('dialog');
  expect(within(dialog).getByText('Eliminar gasto', { selector: 'h2, h2 *' })).toBeInTheDocument();
  expect(dialog).toHaveTextContent('Vas a eliminar el gasto de Transporte del 12-11-2026 por $1.500,00. No se puede deshacer.');
  expect(dialog).toHaveTextContent('No se puede deshacer.');

  fireEvent.click(within(dialog).getByRole('button', { name: 'Eliminar gasto' }));
  await waitFor(() => expect(axios.delete).toHaveBeenCalled());
  expect(axios.delete.mock.calls[0][0]).toContain('7');
  expect(await screen.findByText('El gasto se eliminó correctamente.')).toBeInTheDocument();
});
