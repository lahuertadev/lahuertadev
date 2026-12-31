import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import UserDetail from './UserDetail';
import { ToastProvider } from '../../../context/ToastContext';
import { authUsersUrl } from '../../../constants/urls';

jest.mock('axios', () => ({ get: jest.fn(), patch: jest.fn() }));
jest.mock('../../../context/AuthContext', () => ({ useAuth: () => ({ user: { id: 1 } }) }));

const USER = {
  id: 7, email: 'juan@test.com', username: 'juan', first_name: 'Juan', last_name: 'Pérez', role: 'employee',
  is_active: false, approved_at: null, last_login: null, date_joined: '2026-12-01T10:00:00-03:00',
};

const setMobile = (isMobile) => {
  window.matchMedia = (query) => ({
    matches: isMobile && query.includes('max-width'), media: query,
    addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn(),
  });
};

const renderDetail = async (user = USER) => {
  axios.get.mockResolvedValue({ data: user });
  render(
    <ToastProvider>
      <MemoryRouter initialEntries={[`/user/detail/${user.id}`]}>
        <Routes><Route path="/user/detail/:id" element={<UserDetail />} /></Routes>
      </MemoryRouter>
    </ToastProvider>,
  );
  await screen.findByText('juan@test.com');
};

afterEach(() => jest.clearAllMocks());

describe('en mobile', () => {
  beforeEach(() => setMobile(true));

  test('se cambia el rol desde el detalle', async () => {
    axios.patch.mockResolvedValue({ data: { ...USER, role: 'administrator' } });
    await renderDetail();

    fireEvent.change(screen.getByLabelText('Rol'), { target: { value: 'administrator' } });

    expect(axios.patch).toHaveBeenCalledWith(`${authUsersUrl}7/role/`, { role: 'administrator' });
    await waitFor(() => expect(screen.getByLabelText('Rol')).toHaveValue('administrator'));
    expect(screen.getByLabelText('Rol')).not.toBeDisabled();
  });

  test('se cambia el estado desde el detalle y deja de estar pendiente', async () => {
    axios.patch.mockResolvedValue({ data: { ...USER, is_active: true, approved_at: '2026-12-30T10:00:00-03:00' } });
    await renderDetail();
    expect(screen.getByText('Pendiente')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Estado'), { target: { value: 'true' } });

    expect(axios.patch).toHaveBeenCalledWith(`${authUsersUrl}7/status/`, { is_active: true });
    await waitFor(() => expect(screen.queryByText('Pendiente')).toBeNull());
    expect(screen.getByLabelText('Estado')).toHaveValue('true');
  });

  test('si el cambio falla avisa con el error del backend', async () => {
    axios.patch.mockRejectedValue({ response: { data: { detail: 'No se puede cambiar el rol.' } } });
    await renderDetail();

    fireEvent.change(screen.getByLabelText('Rol'), { target: { value: 'administrator' } });

    expect(await screen.findByText('No se puede cambiar el rol.')).toBeInTheDocument();
    await waitFor(() => expect(screen.getByLabelText('Rol')).toHaveValue('employee'));
  });

  test('el propio Socio y otro Socio no se pueden cambiar', async () => {
    await renderDetail({ ...USER, id: 1 });
    expect(screen.queryByLabelText('Rol')).toBeNull();
    expect(screen.queryByLabelText('Estado')).toBeNull();
  });
});

test('en desktop el rol y el estado se ven sin select (se cambian en la grilla)', async () => {
  setMobile(false);
  await renderDetail();

  expect(screen.queryByLabelText('Rol')).toBeNull();
  expect(screen.queryByLabelText('Estado')).toBeNull();
  expect(screen.getByText('Empleado')).toBeInTheDocument();
  expect(screen.getByText('Pendiente')).toBeInTheDocument();
});

test('muestra la última conexión, o "Nunca" si no inició sesión', async () => {
  setMobile(false);
  await renderDetail();

  expect(screen.getByText('Nunca')).toBeInTheDocument();
});
