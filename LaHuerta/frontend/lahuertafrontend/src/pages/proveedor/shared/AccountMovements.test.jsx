import React from 'react';
import { render, screen } from '@testing-library/react';
import AccountMovements, { formatSignedAmount } from './AccountMovements';

const PURCHASE = {
  id: 1, fecha: '2026-12-02', tipo: 'COMPRA', descripcion: 'Compra', importe: '400000.00',
  saldo_anterior: '2730000.00', saldo_posterior: '3130000.00', numero_cheque: null,
};
const REJECTED_CHECK = {
  id: 2, fecha: '2026-12-09', tipo: 'CHEQUE_CLIENTE_RECHAZADO', descripcion: 'Cheque de cliente rechazado',
  importe: '150000.00', saldo_anterior: '3130000.00', saldo_posterior: '3280000.00', numero_cheque: '4521',
};

test('muestra cada movimiento con su fecha, el importe con signo y el saldo antes y después', () => {
  render(<AccountMovements movements={[PURCHASE]} />);

  expect(screen.getByRole('heading', { name: 'Cuenta corriente del proveedor' })).toBeInTheDocument();
  expect(screen.getByText('Compra')).toBeInTheDocument();
  expect(screen.getByText('02-12-2026')).toBeInTheDocument();
  expect(screen.getByText('+$400.000,00')).toBeInTheDocument();
  expect(screen.getByText('$2.730.000,00')).toBeInTheDocument();
  expect(screen.getByText('$3.130.000,00')).toBeInTheDocument();
});

test('un movimiento de un cheque muestra el número del cheque', () => {
  render(<AccountMovements movements={[PURCHASE, REJECTED_CHECK]} />);

  expect(screen.getByText('Cheque de cliente rechazado')).toBeInTheDocument();
  expect(screen.getByText('09-12-2026 · Cheque N° 4521')).toBeInTheDocument();
});

test('sin movimientos no muestra la sección', () => {
  const { container } = render(<AccountMovements movements={[]} />);

  expect(container).toBeEmptyDOMElement();
});

test('sin el dato en la respuesta tampoco la muestra', () => {
  const { container } = render(<AccountMovements />);

  expect(container).toBeEmptyDOMElement();
});

test.each([
  ['400000.00', '+$400.000,00'],
  ['-400000.00', '-$400.000,00'],
])('formatSignedAmount(%s) = %s', (amount, expected) => {
  expect(formatSignedAmount(amount)).toBe(expected);
});
