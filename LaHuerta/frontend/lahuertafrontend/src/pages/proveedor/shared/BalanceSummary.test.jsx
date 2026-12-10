import React from 'react';
import { render, screen } from '@testing-library/react';
import BalanceSummary, { balanceAfter } from './BalanceSummary';

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
});

test('muestra el total y la cuenta corriente antes y después', () => {
  render(<BalanceSummary totalLabel="Total de la compra" total={1800000} current="3500000.00" change={1800000} />);

  expect(screen.getByText('Total de la compra')).toBeInTheDocument();
  expect(screen.getByTestId('balance-summary-total')).toHaveTextContent('$1.800.000,00');
  expect(screen.getByTestId('balance-summary-current')).toHaveTextContent('$3.500.000,00');
  expect(screen.getByTestId('balance-summary-after')).toHaveTextContent('$5.300.000,00');
});

test('un cambio negativo baja el saldo', () => {
  render(<BalanceSummary total={100000} current="250000.00" change={-100000} />);

  expect(screen.getByTestId('balance-summary-after')).toHaveTextContent('$150.000,00');
});

test('al cambiar el total anima los importes hasta el valor nuevo', async () => {
  const { rerender } = render(<BalanceSummary total={1000} current="5000.00" change={1000} />);

  rerender(<BalanceSummary total={2000} current="5000.00" change={2000} />);

  expect(await screen.findByText('$2.000,00')).toBeInTheDocument();
  expect(await screen.findByText('$7.000,00')).toBeInTheDocument();
});

test('el ícono de ayuda explica el saldo actual y el posterior', () => {
  render(<BalanceSummary total={100} current="0" change={100} helpText="Saldo actual y después de esta compra." />);

  expect(screen.getByLabelText('Saldo actual y después de esta compra.')).toBeInTheDocument();
});

test('sin datos muestra ceros', () => {
  render(<BalanceSummary />);

  expect(screen.getByText('Total')).toBeInTheDocument();
  expect(screen.getByTestId('balance-summary-total')).toHaveTextContent('$0,00');
  expect(screen.getByTestId('balance-summary-after')).toHaveTextContent('$0,00');
});

test.each([
  ['1000.00', 500, 1500],
  ['1000.00', -1500, -500],
  [undefined, 300, 300],
  ['1000.00', undefined, 1000],
])('balanceAfter(%s, %s) = %s', (current, change, expected) => {
  expect(balanceAfter(current, change)).toBe(expected);
});
