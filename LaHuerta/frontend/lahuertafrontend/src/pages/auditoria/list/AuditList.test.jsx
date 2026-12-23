import React from 'react';
import { render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios from 'axios';
import AuditList, { mapAuditData, userOptions } from '.';
import { auditUrl, authUsersUrl } from '../../../constants/urls';
import { ToastProvider } from '../../../context/ToastContext';
import { BADGE_COLORS } from '../../../constants/badgeColors';

jest.mock('axios', () => ({ get: jest.fn(), delete: jest.fn() }));
jest.mock('../../../components/DatePicker', () => ({ label }) => <span>{label}</span>);

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});

afterEach(() => jest.clearAllMocks());

const CHANGE = {
  id: 'buy-108',
  change_id: 108,
  date: '2026-12-17T18:42:00',
  user: 'Pablo Antúnez',
  entity: 'buy',
  entity_label: 'Compras',
  record_id: 1048,
  record_label: 'Compra N.º 1048 del 16/12/2026',
  type: 'cancelled',
  type_label: 'Anulación',
};

test('mapAuditData arma la fila con la ruta de su detalle como id', () => {
  expect(mapAuditData([CHANGE])).toEqual([{
    id: 'buy/1048/108',
    date: '17/12/2026 18:42',
    shortDate: '17/12 18:42',
    user: 'Pablo Antúnez',
    section: 'Compras',
    record: 'Compra N.º 1048 del 16/12/2026',
    mobileRecord: 'Compra N.º 1048 del 16/12/2026',
    type: 'cancelled',
    typeLabel: 'Anulación',
  }]);
});

test('en mobile un cliente o un proveedor llevan la sección delante de su nombre', () => {
  const [row] = mapAuditData([{ ...CHANGE, entity: 'client', entity_label: 'Clientes', record_label: 'Verdulería Don Tito' }]);

  expect(row.mobileRecord).toBe('Cliente · Verdulería Don Tito');
  expect(row.record).toBe('Verdulería Don Tito');
});

test('un cambio sin usuario se muestra como "Sin usuario"', () => {
  expect(mapAuditData([{ ...CHANGE, user: null }])[0].user).toBe('Sin usuario');
});

test('userOptions usa el nombre completo o, si no tiene, el nombre de usuario', () => {
  expect(userOptions([
    { id: 1, first_name: 'Marta', last_name: 'Gómez', username: 'marta' },
    { id: 2, first_name: '', last_name: '', username: 'juan' },
  ])).toEqual([{ name: 'Marta Gómez', value: 1 }, { name: 'juan', value: 2 }]);
});

test('pide los cambios y los usuarios para el filtro, y muestra el tipo con su etiqueta', async () => {
  axios.get.mockImplementation((url) => Promise.resolve({ data: url === auditUrl ? [CHANGE] : [] }));

  render(<ToastProvider><MemoryRouter><AuditList /></MemoryRouter></ToastProvider>);

  expect(await screen.findByText('17/12/2026 18:42')).toBeInTheDocument();
  const grid = document.querySelector('.MuiDataGrid-root');
  expect(within(grid).getByText('Anulación')).toHaveStyle({ color: BADGE_COLORS.red.color });
  await waitFor(() => expect(axios.get).toHaveBeenCalledWith(authUsersUrl));
  expect(screen.queryByRole('button', { name: /Nuev/ })).toBeNull();
  const headers = screen.getAllByRole('columnheader').map((header) => header.textContent);
  expect(headers).toEqual(expect.arrayContaining(['Fecha', 'Usuario', 'Sección', 'Registro', 'Tipo']));
  expect(headers).not.toContain('Cambio');
});

describe('en mobile', () => {
  beforeAll(() => {
    window.matchMedia = (query) => ({ matches: true, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
  });

  afterAll(() => {
    window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
  });

  test('muestra solo Cambio (registro, usuario y fecha corta) y Tipo', async () => {
    axios.get.mockImplementation((url) => Promise.resolve({ data: url === auditUrl ? [CHANGE] : [] }));

    render(<ToastProvider><MemoryRouter><AuditList /></MemoryRouter></ToastProvider>);

    expect(await screen.findByText('Pablo Antúnez · 17/12 18:42')).toBeInTheDocument();
    const headers = screen.getAllByRole('columnheader').map((header) => header.textContent);
    expect(headers).toEqual(['Cambio', 'Tipo']);
  });
});
