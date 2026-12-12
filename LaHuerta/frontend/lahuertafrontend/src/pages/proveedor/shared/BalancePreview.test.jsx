import React from 'react';
import { render, screen } from '@testing-library/react';
import BalancePreview, { balanceAfter } from './BalancePreview';

const valueOf = (label) => screen.getByText(label).parentElement.nextSibling.textContent;

test('muestra el saldo actual y el que queda con el cambio', () => {
  render(<BalancePreview current="2730000.00" change={400000} afterLabel="Saldo después de la compra" />);

  expect(valueOf('Saldo actual')).toBe('$2.730.000,00');
  expect(valueOf('Saldo después de la compra')).toBe('$3.130.000,00');
});

test('un cambio negativo baja el saldo', () => {
  render(<BalancePreview current="250000.00" change={-100000} />);

  expect(valueOf('Saldo después')).toBe('$150.000,00');
});

test('sin cambio el saldo después es el actual', () => {
  render(<BalancePreview current="250000.00" change={0} />);

  expect(valueOf('Saldo después')).toBe('$250.000,00');
});

test.each([
  ['1000.00', 500, 1500],
  ['1000.00', -1500, -500],
  [undefined, 300, 300],
  ['1000.00', undefined, 1000],
])('balanceAfter(%s, %s) = %s', (current, change, expected) => {
  expect(balanceAfter(current, change)).toBe(expected);
});
