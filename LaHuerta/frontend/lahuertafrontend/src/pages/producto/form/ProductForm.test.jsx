import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import ProductForm from './productForm';

jest.mock('axios', () => ({ get: jest.fn(), post: jest.fn(), put: jest.fn() }));
const mockShowToast = jest.fn();
jest.mock('../../../context/ToastContext', () => ({ useToast: () => ({ showToast: mockShowToast }) }));

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});
beforeEach(() => axios.get.mockResolvedValue({ data: [] }));
afterEach(() => jest.clearAllMocks());

const renderForm = async (path = '/product/create') => {
  render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/product/create" element={<ProductForm />} />
        <Route path="/product/edit/:id" element={<ProductForm />} />
        <Route path="/product" element={<p>Listado de productos</p>} />
      </Routes>
    </MemoryRouter>,
  );
  await screen.findByText('Información General');
};

test('arriba tiene los breadcrumbs y Volver; abajo Cancelar y Registrar producto', async () => {
  await renderForm();

  expect(screen.getByText('Nuevo')).toBeInTheDocument();
  // Volver: arriba (PageHeader) y el de mobile al pie, que en desktop queda oculto por CSS.
  expect(screen.getAllByRole('button', { name: /Volver/ })).toHaveLength(2);
  expect(screen.getByRole('button', { name: 'Cancelar' })).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /Registrar producto/ })).toHaveAttribute('type', 'submit');
});

test('Cancelar vuelve al listado sin guardar', async () => {
  await renderForm();

  fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));

  expect(await screen.findByText('Listado de productos')).toBeInTheDocument();
  expect(axios.post).not.toHaveBeenCalled();
});

const PRODUCT = {
  id: 7,
  descripcion: 'Tomate',
  categoria: { id: 1, descripcion: 'Verduras' },
  tipo_contenedor: { id: 2, descripcion: 'Cajón' },
  tipo_unidad: { id: 3, descripcion: 'Kilo', tipo_medicion: 'PESO' },
  cantidad_por_bulto: null,
  peso_aproximado: 18,
};

const renderEditForm = async () => {
  axios.get.mockImplementation((url) =>
    Promise.resolve({ data: url.endsWith('/7/') ? PRODUCT : [] }));
  await renderForm('/product/edit/7');
  await waitFor(() => expect(screen.getByDisplayValue('Tomate')).toBeInTheDocument());
};

test('al editar muestra el toast de confirmación y vuelve al listado', async () => {
  axios.put.mockResolvedValue({ data: PRODUCT });
  await renderEditForm();

  fireEvent.click(screen.getByDisplayValue('Tomate').closest('form').querySelector('button[type="submit"]'));

  expect(await screen.findByText('Listado de productos')).toBeInTheDocument();
  expect(mockShowToast).toHaveBeenCalledWith('El producto se actualizó correctamente.');
});

test('si el backend rechaza el guardado muestra el error en un toast y no sale del formulario', async () => {
  axios.put.mockRejectedValue({ response: { data: { error: 'Ya existe un producto con esa descripción.' } } });
  await renderEditForm();

  fireEvent.click(screen.getByDisplayValue('Tomate').closest('form').querySelector('button[type="submit"]'));

  await waitFor(() =>
    expect(mockShowToast).toHaveBeenCalledWith('Ya existe un producto con esa descripción.', { variant: 'error' }));
  expect(screen.queryByText('Listado de productos')).not.toBeInTheDocument();
});

test('si la descripción ya existe muestra el aviso en el campo y conserva lo cargado', async () => {
  axios.put.mockRejectedValue({
    response: { status: 400, data: { descripcion: ['Producto con esa descripción ya existe.'] } },
  });
  await renderEditForm();

  fireEvent.click(screen.getByDisplayValue('Tomate').closest('form').querySelector('button[type="submit"]'));

  expect(await screen.findByText('Producto con esa descripción ya existe.')).toBeInTheDocument();
  expect(screen.getByDisplayValue('Tomate')).toBeInTheDocument();
  expect(screen.getByDisplayValue('18')).toBeInTheDocument();
  expect(mockShowToast).not.toHaveBeenCalled();
  expect(screen.queryByText('Listado de productos')).not.toBeInTheDocument();
});
