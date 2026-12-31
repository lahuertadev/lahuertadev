import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import Grid from '.';

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(), addListener: jest.fn(), removeListener: jest.fn() });
});

const rows = [{ id: 1, lastLogin: '2026-12-30T14:30:00-03:00', exact: '30/12/2026 14:30' }];

test('una columna con tooltip lo muestra al pasar el mouse aunque el texto no esté cortado', async () => {
  const columns = [{ field: 'lastLogin', headerName: 'Última conexión', width: 170, valueFormatter: () => 'hace 3 horas', tooltip: (row) => row.exact }];
  render(<Grid rows={rows} columns={columns} multiSelect={false} />);

  fireEvent.mouseOver(screen.getByText('hace 3 horas'));

  expect(await screen.findByRole('tooltip')).toHaveTextContent('30/12/2026 14:30');
});

test('sin tooltip propio una celda con texto completo no muestra tooltip', async () => {
  const columns = [{ field: 'exact', headerName: 'Fecha', width: 170 }];
  render(<Grid rows={rows} columns={columns} multiSelect={false} />);

  fireEvent.mouseOver(screen.getByText('30/12/2026 14:30'));

  await new Promise((resolve) => setTimeout(resolve, 200));
  expect(screen.queryByRole('tooltip')).toBeNull();
});
