import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import ProductDetail from '.';
import { productUrl } from '../../../constants/urls';
import { ToastProvider } from '../../../context/ToastContext';

jest.mock('axios', () => ({ get: jest.fn(), delete: jest.fn() }));

const PRODUCT = {
  id: 5,
  descripcion: 'Tomate perita',
  categoria: { descripcion: 'Verduras' },
  tipo_contenedor: { descripcion: 'Cajón' },
  tipo_unidad: { descripcion: 'Kilogramo', tipo_medicion: 'PESO' },
  peso_aproximado: 18,
};

// En mobile el detalle tiene Eliminar (el listado no tiene columna de acciones).
beforeAll(() => {
  window.matchMedia = (query) => ({ matches: true, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});
beforeEach(() => axios.get.mockResolvedValue({ data: PRODUCT }));
afterEach(() => jest.clearAllMocks());

const renderDetail = async () => {
  render(
    <ToastProvider>
      <MemoryRouter initialEntries={['/product/detail/5']}>
        <Routes>
          <Route path="/product/detail/:id" element={<ProductDetail />} />
          <Route path="/product" element={<p>Listado de productos</p>} />
        </Routes>
      </MemoryRouter>
    </ToastProvider>,
  );
  await screen.findByText('Información General');
};

const openDeleteDialog = async () => {
  fireEvent.click(screen.getByRole('button', { name: /^Eliminar$/ }));
  return screen.findByRole('dialog');
};

test('el diálogo de eliminar es el mismo que el del listado', async () => {
  await renderDetail();

  const dialog = await openDeleteDialog();

  expect(dialog).toHaveTextContent('Vas a eliminar el producto Tomate perita. No se puede deshacer.');
  expect(dialog).toHaveTextContent('No se puede eliminar si está en una lista de precios, una factura o una compra.');
  expect(within(dialog).getByRole('button', { name: 'Eliminar producto' })).toBeInTheDocument();
});

test('al eliminar vuelve al listado con un toast', async () => {
  axios.delete.mockResolvedValue({});
  await renderDetail();

  const dialog = await openDeleteDialog();
  fireEvent.click(within(dialog).getByRole('button', { name: 'Eliminar producto' }));

  await waitFor(() => expect(axios.delete).toHaveBeenCalledWith(`${productUrl}5/`));
  expect(await screen.findByText('Listado de productos')).toBeInTheDocument();
  expect(screen.getByText('El producto se eliminó correctamente.')).toBeInTheDocument();
});

test('si el backend no deja eliminarlo, muestra el motivo y se queda en el detalle', async () => {
  axios.delete.mockRejectedValue({ response: { status: 400, data: { detail: 'El producto está asociado a una factura y no puede ser eliminado.' } } });
  await renderDetail();

  const dialog = await openDeleteDialog();
  fireEvent.click(within(dialog).getByRole('button', { name: 'Eliminar producto' }));

  expect(await screen.findByText('El producto está asociado a una factura y no puede ser eliminado.')).toBeInTheDocument();
  expect(screen.getByText('Información General')).toBeInTheDocument();
});
