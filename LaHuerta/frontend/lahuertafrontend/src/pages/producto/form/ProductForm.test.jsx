import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import ProductForm from './productForm';

jest.mock('axios', () => ({ get: jest.fn(), post: jest.fn(), put: jest.fn() }));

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
