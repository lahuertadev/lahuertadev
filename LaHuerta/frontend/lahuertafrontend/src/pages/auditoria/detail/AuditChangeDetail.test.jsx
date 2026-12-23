import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import AuditChangeDetail from './AuditChangeDetail';
import { auditUrl } from '../../../constants/urls';
import { BADGE_COLORS } from '../../../constants/badgeColors';

jest.mock('axios', () => ({ get: jest.fn() }));

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
});

afterEach(() => jest.clearAllMocks());

const TRAIL = {
  entity_label: 'Cheques',
  record_label: 'Cheque N.º 45871',
  created_by: 'Marta Gómez',
  created_at: '2026-12-05T10:14:00',
  updated_by: 'Juan Pérez',
  updated_at: '2026-12-17T11:05:00',
  cancelled_by: null,
  cancelled_at: null,
  changes: [
    {
      id: 9, date: '2026-12-17T11:05:00', user: 'Juan Pérez', type: 'updated', type_label: 'Modificación', reason: null,
      fields: [{ field: 'importe', label: 'Importe', old: '10000.00', new: '12500.00' }],
    },
    { id: 3, date: '2026-12-05T10:14:00', user: 'Marta Gómez', type: 'created', type_label: 'Alta', reason: null, fields: [] },
  ],
};

const renderDetail = (path = '/audit/detail/checks/15/9', state = undefined, trail = TRAIL) => {
  axios.get.mockResolvedValue({ data: trail });
  render(
    <MemoryRouter initialEntries={[{ pathname: path, state }]}>
      <Routes>
        <Route path="/audit/detail/:entity/:recordId/:changeId" element={<AuditChangeDetail />} />
        <Route path="/audit" element={<div>Listado de auditoría</div>} />
        <Route path="/check/detail/:id" element={<div>Detalle del cheque</div>} />
      </Routes>
    </MemoryRouter>,
  );
};

test('pide el historial del registro de la ruta', async () => {
  renderDetail();

  await screen.findAllByText('Cheque N.º 45871');
  expect(axios.get).toHaveBeenCalledWith(`${auditUrl}checks/15/`);
});

test('muestra quién hizo el cambio, cuándo, y los campos con su valor anterior y el nuevo', async () => {
  renderDetail();

  expect(await screen.findByText('Modificación', { selector: 'span' })).toHaveStyle({ color: BADGE_COLORS.yellow.color });
  expect(screen.getAllByText('Juan Pérez').length).toBeGreaterThan(0);
  expect(screen.getByText('17/12/2026 11:05')).toBeInTheDocument();
  const field = screen.getByText('Importe').closest('li');
  expect(field).toHaveTextContent('Antes: 10000.00');
  expect(field).toHaveTextContent('Después: 12500.00');
  expect(screen.getByText('10000.00', { exact: false }).closest('span')).toHaveClass('line-through');
});

test('lista los otros cambios del registro y abre su detalle', async () => {
  renderDetail();

  fireEvent.click(await screen.findByRole('button', { name: /Alta Marta Gómez/ }));

  expect(await screen.findByText('Se cargó el registro. En un alta no hay valores anteriores.')).toBeInTheDocument();
});

test('Ver registro lleva al detalle del registro', async () => {
  renderDetail();

  fireEvent.click(await screen.findByRole('button', { name: /Ver registro/ }));

  expect(await screen.findByText('Detalle del cheque')).toBeInTheDocument();
});

test('un registro borrado no ofrece Ver registro', async () => {
  renderDetail('/audit/detail/checks/15/9', undefined, {
    ...TRAIL,
    changes: [{ id: 12, date: '2026-12-18T09:00:00', user: 'Juan Pérez', type: 'deleted', type_label: 'Baja', reason: null, fields: [] }, ...TRAIL.changes],
  });

  await screen.findAllByText('Cheque N.º 45871');
  expect(screen.queryByRole('button', { name: /Ver registro/ })).toBeNull();
});

test('un guardado sin cambios se muestra con la fila del listado', async () => {
  renderDetail('/audit/detail/checks/15/77', {
    item: { date: '16/12/2026 09:47', user: 'Juan Pérez', type: 'updated', typeLabel: 'Modificación', record: 'Cheque N.º 45871' },
  });

  expect(await screen.findByText('Se guardó el registro sin cambios en sus campos.')).toBeInTheDocument();
  expect(screen.getByText('16/12/2026 09:47')).toBeInTheDocument();
});

test('un cambio que no está en el historial y sin fila del listado avisa que no se encontró', async () => {
  renderDetail('/audit/detail/checks/15/77');

  expect(await screen.findByText('No se encontró el cambio.')).toBeInTheDocument();
});

test('Volver lleva al listado de auditoría', async () => {
  renderDetail();

  const backButtons = await screen.findAllByRole('button', { name: /Volver/ });
  fireEvent.click(backButtons[backButtons.length - 1]);

  expect(await screen.findByText('Listado de auditoría')).toBeInTheDocument();
});

test('el primer cambio de un registro anterior a la auditoría explica por qué no muestra los campos', async () => {
  renderDetail('/audit/detail/checks/15/4', undefined, {
    ...TRAIL,
    changes: [{ id: 4, date: '2026-12-18T08:39:00', user: 'Pablo Antúnez', type: 'updated', type_label: 'Modificación', reason: null, first_recorded: true, fields: [] }],
  });

  expect(await screen.findByText(/se cargó antes de que existiera la auditoría/)).toBeInTheDocument();
});
