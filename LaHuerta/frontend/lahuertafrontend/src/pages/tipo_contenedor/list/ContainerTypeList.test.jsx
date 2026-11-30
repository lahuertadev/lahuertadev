import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios from 'axios';
import ContainerTypeList from '.';
import { containerTypeUrl } from '../../../constants/urls';
import { ToastProvider } from '../../../context/ToastContext';

jest.mock('axios', () => ({ get: jest.fn(), post: jest.fn(), put: jest.fn(), delete: jest.fn() }));

const CONTAINER_TYPES = [
  { id: 1, descripcion: 'Cajón', abreviacion: 'caj', requiere_vacio: true, is_system: true },
  { id: 2, descripcion: 'Jaula', abreviacion: 'jau', requiere_vacio: true, is_system: false },
  { id: 3, descripcion: 'Bolsa', abreviacion: 'bol', requiere_vacio: false, is_system: false },
];

const renderList = async () => {
  render(
    <ToastProvider>
      <MemoryRouter>
        <ContainerTypeList />
      </MemoryRouter>
    </ToastProvider>,
  );
  await screen.findByText('Jaula');
};

const tileOf = (name) => screen.getAllByRole('article').find((tile) => tile.textContent.includes(name));

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});
beforeEach(() => axios.get.mockResolvedValue({ data: CONTAINER_TYPES }));
afterEach(() => jest.clearAllMocks());

test('cada tarjeta muestra la abreviatura y si lleva vacío o no; los del sistema tienen candado', async () => {
  await renderList();

  expect(tileOf('Jaula')).toHaveTextContent('Abreviatura: jau');
  expect(within(tileOf('Jaula')).getByText('Lleva vacío')).toBeInTheDocument();
  expect(tileOf('Bolsa')).toHaveTextContent('Abreviatura: bol');
  expect(within(tileOf('Bolsa')).getByText('Sin vacío')).toBeInTheDocument();
  expect(within(tileOf('Cajón')).getByRole('img', { name: /Registro del sistema/ })).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Editar Cajón' })).toBeNull();
});

test('el alta arranca con "Lleva vacío" en Sí y manda todos los campos', async () => {
  axios.post.mockResolvedValue({ data: { id: 4 } });
  await renderList();

  fireEvent.click(screen.getByRole('button', { name: /Nuevo tipo de contenedor/ }));
  expect(screen.getByRole('checkbox', { name: 'Lleva vacío' })).toBeChecked();
  fireEvent.change(screen.getByLabelText('Descripción'), { target: { value: ' Bandeja ' } });
  fireEvent.change(screen.getByLabelText('Abreviatura'), { target: { value: 'ban' } });
  fireEvent.click(screen.getByRole('button', { name: 'Guardar' }));

  await waitFor(() => expect(axios.post).toHaveBeenCalledWith(containerTypeUrl, { descripcion: 'Bandeja', abreviacion: 'ban', requiere_vacio: true }));
  expect(await screen.findByText('"Bandeja" se agregó correctamente.')).toBeInTheDocument();
});

test('la descripción tiene como máximo 10 caracteres', async () => {
  await renderList();

  fireEvent.click(screen.getByRole('button', { name: /Nuevo tipo de contenedor/ }));
  fireEvent.change(screen.getByLabelText('Descripción'), { target: { value: 'Contenedores' } });
  fireEvent.change(screen.getByLabelText('Abreviatura'), { target: { value: 'con' } });
  fireEvent.click(screen.getByRole('button', { name: 'Guardar' }));

  expect(await screen.findByText('Máximo 10 caracteres.')).toBeInTheDocument();
  expect(axios.post).not.toHaveBeenCalled();
});

test('edita con los valores cargados y puede dejar de pedir vacío', async () => {
  axios.put.mockResolvedValue({ data: {} });
  await renderList();

  fireEvent.click(screen.getByRole('button', { name: 'Editar Jaula' }));
  const emptySwitch = screen.getByRole('checkbox', { name: 'Lleva vacío' });
  expect(emptySwitch).toBeChecked();
  fireEvent.click(emptySwitch);
  fireEvent.click(screen.getByRole('button', { name: 'Guardar' }));

  await waitFor(() => expect(axios.put).toHaveBeenCalledWith(`${containerTypeUrl}2/`, { descripcion: 'Jaula', abreviacion: 'jau', requiere_vacio: false }));
});

test('la descripción repetida muestra el error del backend en rojo y la tarjeta queda abierta', async () => {
  axios.put.mockRejectedValue({ response: { status: 400, data: { descripcion: ['Ya existe un tipo de contenedor con esa descripción.'] } } });
  await renderList();

  fireEvent.click(screen.getByRole('button', { name: 'Editar Jaula' }));
  fireEvent.change(screen.getByLabelText('Descripción'), { target: { value: 'Bolsa' } });
  fireEvent.click(screen.getByRole('button', { name: 'Guardar' }));

  expect(await screen.findByText(/Ya existe un tipo de contenedor con esa descripción/)).toBeInTheDocument();
  expect(screen.getByRole('form', { name: 'Editar tipo de contenedor' })).toBeInTheDocument();
});

test('el diálogo de eliminar dice que no se puede si tiene productos o vacíos', async () => {
  axios.delete.mockRejectedValue({ response: { status: 400, data: { error: 'El tipo de contenedor seleccionado tiene productos asociados' } } });
  await renderList();

  fireEvent.click(screen.getByRole('button', { name: 'Eliminar Bolsa' }));
  expect(screen.getByText(/si algún producto tiene el tipo de contenedor o si está cargado en un movimiento de vacíos/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Eliminar tipo de contenedor' }));

  expect(await screen.findByText(/tiene productos asociados/)).toBeInTheDocument();
});
