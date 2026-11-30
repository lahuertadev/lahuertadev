import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios from 'axios';
import PriceListList from '.';
import { ToastProvider } from '../../../context/ToastContext';

jest.mock('axios', () => ({ get: jest.fn(), delete: jest.fn() }));

const PRICE_LISTS = [{ id: 3, nombre: 'Mayorista', fecha_actualizacion: '2026-11-20' }];

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});
beforeEach(() => axios.get.mockResolvedValue({ data: PRICE_LISTS }));
afterEach(() => jest.clearAllMocks());

const renderList = async () => {
  render(<ToastProvider><MemoryRouter><PriceListList /></MemoryRouter></ToastProvider>);
  await waitFor(() => expect(document.querySelector('[data-id="3"]')).not.toBeNull());
};

test('Detalle, Editar y Eliminar van juntos en la columna Acción', async () => {
  await renderList();

  expect(screen.getByText('Acción')).toBeInTheDocument();
  const actions = document.querySelector('[data-id="3"] [data-field="actions"]');
  expect(actions.querySelector('[data-tour="grid-detail"]')).not.toBeNull();
  expect(actions.querySelector('[data-tour="grid-edit"]')).not.toBeNull();
  expect(actions.querySelector('[data-tour="grid-delete"]')).not.toBeNull();
});

test('el diálogo de eliminar dice qué pasa y cuándo no se puede, y el botón dice la acción', async () => {
  axios.delete.mockResolvedValue({});
  await renderList();

  fireEvent.click(document.querySelector('[data-id="3"] [data-tour="grid-delete"]'));

  const dialog = await screen.findByRole('dialog');
  expect(within(dialog).getByText('Eliminar lista de precios', { selector: 'h2, h2 *' })).toBeInTheDocument();
  expect(dialog).toHaveTextContent('Vas a eliminar la lista de precios Mayorista. No se puede deshacer.');
  expect(dialog).toHaveTextContent('Se eliminan todos los precios cargados en la lista.');
  expect(dialog).toHaveTextContent('No se puede eliminar si está asignada a algún cliente');

  fireEvent.click(within(dialog).getByRole('button', { name: 'Eliminar lista' }));
  await waitFor(() => expect(axios.delete).toHaveBeenCalled());
  expect(await screen.findByText('La lista de precios se eliminó correctamente.')).toBeInTheDocument();
});

test('si la lista está asignada a clientes, el motivo del backend va en un toast', async () => {
  axios.delete.mockRejectedValue({ response: { status: 400, data: { error: 'No se puede eliminar la lista "Mayorista": está asignada a 2 clientes. Asignales otra lista de precios primero.' } } });
  await renderList();

  fireEvent.click(document.querySelector('[data-id="3"] [data-tour="grid-delete"]'));
  const dialog = await screen.findByRole('dialog');
  fireEvent.click(within(dialog).getByRole('button', { name: 'Eliminar lista' }));

  expect(await screen.findByText(/está asignada a 2 clientes/)).toBeInTheDocument();
});
