import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios from 'axios';
import ProductsList from '.';
import { productUrl } from '../../../constants/urls';
import { ToastProvider } from '../../../context/ToastContext';

jest.mock('axios', () => ({ get: jest.fn(), delete: jest.fn() }));

const PRODUCTS = [{
  id: 5,
  descripcion: 'Tomate perita',
  categoria: { descripcion: 'Verduras' },
  tipo_contenedor: { descripcion: 'Cajón' },
  tipo_unidad: { descripcion: 'Kilogramo' },
}];

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});
beforeEach(() => axios.get.mockResolvedValue({ data: PRODUCTS }));
afterEach(() => jest.clearAllMocks());

const renderList = async () => {
  render(<ToastProvider><MemoryRouter><ProductsList /></MemoryRouter></ToastProvider>);
  await waitFor(() => expect(document.querySelector('[data-id="5"]')).not.toBeNull());
};

test('Detalle, Editar y Eliminar van juntos en la columna Acción', async () => {
  await renderList();

  expect(screen.getByText('Acción')).toBeInTheDocument();
  const actions = document.querySelector('[data-id="5"] [data-field="actions"]');
  expect(actions.querySelector('[data-tour="grid-detail"]')).not.toBeNull();
  expect(actions.querySelector('[data-tour="grid-edit"]')).not.toBeNull();
  expect(actions.querySelector('[data-tour="grid-delete"]')).not.toBeNull();
});

test('el diálogo de eliminar dice qué pasa y cuándo no se puede, y el botón dice la acción', async () => {
  axios.delete.mockResolvedValue({});
  await renderList();

  fireEvent.click(document.querySelector('[data-id="5"] [data-tour="grid-delete"]'));

  const dialog = await screen.findByRole('dialog');
  expect(within(dialog).getByText('Eliminar producto', { selector: 'h2, h2 *' })).toBeInTheDocument();
  expect(dialog).toHaveTextContent('Vas a eliminar el producto Tomate perita. No se puede deshacer.');
  expect(dialog).toHaveTextContent('Deja de aparecer para elegir en facturas, compras y listas de precios.');
  expect(dialog).toHaveTextContent('No se puede eliminar si está en una lista de precios, una factura o una compra.');

  fireEvent.click(within(dialog).getByRole('button', { name: 'Eliminar producto' }));
  await waitFor(() => expect(axios.delete).toHaveBeenCalledWith(`${productUrl}5/`));
});
