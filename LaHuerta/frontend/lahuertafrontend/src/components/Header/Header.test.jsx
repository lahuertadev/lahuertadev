import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import MiniDrawer from '.';
import { headerOptions } from '../../constants/headerOptions';

jest.mock('axios', () => ({ post: jest.fn() }));
jest.mock('../../hooks/useCsrfToken', () => ({ useCsrfToken: () => 'token' }));
jest.mock('../../context/AuthContext', () => ({ useAuth: () => ({ user: { role: 'administrator' }, clearUser: jest.fn() }) }));
jest.mock('../../context/ThemeModeContext', () => ({ useThemeMode: () => ({ mode: 'light', toggleMode: jest.fn() }) }));

const CATALOGS = headerOptions.find((option) => option.text === 'Catálogos');

const renderMenu = (initialPath = '/') => render(
  <MemoryRouter initialEntries={[initialPath]}>
    <MiniDrawer title="La Huerta" menuOptions={[CATALOGS]} open onOpenChange={jest.fn()} />
    <Routes>
      <Route path="*" element={null} />
      <Route path="/category" element={<p>Pantalla de categorías</p>} />
    </Routes>
  </MemoryRouter>,
);

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});

test('Catálogos agrupa sus pantallas bajo los títulos de sección, en orden', () => {
  renderMenu('/product');

  const items = screen.getAllByRole('listitem').map((item) => item.textContent).filter(Boolean);
  const catalogItems = items.slice(items.indexOf('Productos'));
  expect(catalogItems).toEqual([
    'Productos', 'Productos', 'Categorías', 'Tipos de unidad', 'Tipos de contenedor',
    'Clientes y proveedores', 'Condiciones de IVA', 'Bancos', 'Mercados',
    'Finanzas', 'Tipos de gasto',
  ]);
});

test('un título de sección no es un botón; las pantallas sí navegan', () => {
  renderMenu('/product');

  expect(screen.queryByRole('button', { name: 'Clientes y proveedores' })).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'Categorías' }));
  expect(screen.getByText('Pantalla de categorías')).toBeInTheDocument();
});
