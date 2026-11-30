import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios from 'axios';
import ExpenseTypeList from '.';
import { expenseTypeUrl } from '../../../constants/urls';
import { ToastProvider } from '../../../context/ToastContext';

jest.mock('axios', () => ({ get: jest.fn(), post: jest.fn(), put: jest.fn(), delete: jest.fn() }));

const EXPENSE_TYPES = [
  { id: 1, descripcion: 'Sueldos', is_system: true },
  { id: 2, descripcion: 'Fletes', is_system: false },
];

const renderList = async () => {
  render(
    <ToastProvider>
      <MemoryRouter>
        <ExpenseTypeList />
      </MemoryRouter>
    </ToastProvider>,
  );
  await screen.findByText('Fletes');
};

const tileOf = (name) => screen.getAllByRole('article').find((tile) => tile.textContent.includes(name));

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});
beforeEach(() => axios.get.mockResolvedValue({ data: EXPENSE_TYPES }));
afterEach(() => jest.clearAllMocks());

test('lista los tipos de gasto; los del sistema tienen candado y no se editan ni eliminan', async () => {
  await renderList();

  expect(axios.get).toHaveBeenCalledWith(expenseTypeUrl);
  expect(within(tileOf('Sueldos')).getByRole('img', { name: /Registro del sistema/ })).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Editar Sueldos' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Eliminar Sueldos' })).toBeNull();
  expect(screen.getByRole('button', { name: 'Editar Fletes' })).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Eliminar Fletes' })).toBeInTheDocument();
});

test('separa los del sistema de los agregados, cada grupo con su título y en orden alfabético', async () => {
  axios.get.mockResolvedValue({
    data: [
      { id: 5, descripcion: 'Viáticos', is_system: false },
      { id: 1, descripcion: 'Transporte', is_system: true },
      { id: 2, descripcion: 'Alquiler', is_system: true },
      { id: 4, descripcion: 'Fletes', is_system: false },
      { id: 3, descripcion: 'Combustible', is_system: true },
      { id: 6, descripcion: 'Bolsas', is_system: false },
    ],
  });
  await renderList();

  expect(screen.getByRole('heading', { name: /Del sistema/ })).toHaveTextContent('3');
  expect(screen.getByRole('heading', { name: /Agregados/ })).toHaveTextContent('3');
  const tiles = screen.getAllByRole('article').map((tile) => tile.textContent);
  const order = ['Alquiler', 'Combustible', 'Transporte', 'Bolsas', 'Fletes', 'Viáticos'];
  order.forEach((name, position) => expect(tiles[position]).toContain(name));
});

test('da de alta un tipo de gasto con la descripción sin espacios de más', async () => {
  axios.post.mockResolvedValue({ data: { id: 3 } });
  await renderList();

  fireEvent.click(screen.getByRole('button', { name: /Nuevo tipo de gasto/ }));
  fireEvent.change(screen.getByLabelText('Descripción'), { target: { value: ' Luz ' } });
  fireEvent.click(screen.getByRole('button', { name: 'Guardar' }));

  await waitFor(() => expect(axios.post).toHaveBeenCalledWith(expenseTypeUrl, { descripcion: 'Luz' }));
  expect(await screen.findByText('"Luz" se agregó correctamente.')).toBeInTheDocument();
});

test('edita un tipo de gasto', async () => {
  axios.put.mockResolvedValue({ data: {} });
  await renderList();

  fireEvent.click(screen.getByRole('button', { name: 'Editar Fletes' }));
  fireEvent.change(screen.getByLabelText('Descripción'), { target: { value: 'Fletes y envíos' } });
  fireEvent.click(screen.getByRole('button', { name: 'Guardar' }));

  await waitFor(() => expect(axios.put).toHaveBeenCalledWith(`${expenseTypeUrl}2/`, { descripcion: 'Fletes y envíos' }));
});

test('la descripción repetida muestra el error del backend y la tarjeta queda abierta', async () => {
  axios.put.mockRejectedValue({ response: { status: 400, data: { descripcion: ['Ya existe un tipo de gasto con esa descripción.'] } } });
  await renderList();

  fireEvent.click(screen.getByRole('button', { name: 'Editar Fletes' }));
  fireEvent.change(screen.getByLabelText('Descripción'), { target: { value: 'Sueldos' } });
  fireEvent.click(screen.getByRole('button', { name: 'Guardar' }));

  expect(await screen.findByText(/Ya existe un tipo de gasto con esa descripción/)).toBeInTheDocument();
  expect(screen.getByRole('form', { name: 'Editar tipo de gasto' })).toBeInTheDocument();
});

test('el diálogo de eliminar avisa que no se puede si tiene gastos y muestra el motivo del backend', async () => {
  axios.delete.mockRejectedValue({ response: { status: 400, data: { error: 'El tipo de gasto seleccionado tiene gastos cargados' } } });
  await renderList();

  fireEvent.click(screen.getByRole('button', { name: 'Eliminar Fletes' }));
  expect(screen.getByText(/No se puede eliminar si tiene gastos cargados/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Eliminar tipo de gasto' }));

  await waitFor(() => expect(axios.delete).toHaveBeenCalledWith(`${expenseTypeUrl}2/`));
  expect(await screen.findByText(/tiene gastos cargados/)).toBeInTheDocument();
});
