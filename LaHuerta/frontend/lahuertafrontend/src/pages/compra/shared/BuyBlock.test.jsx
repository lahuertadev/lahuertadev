import React from 'react';
import { render, screen } from '@testing-library/react';
import BuyBlock from './BuyBlock';

const SUPPLIER = { id: 7, label: 'Ricardo', nombre: 'Ricardo', puesto: 27, cuenta_corriente: '5000.00', contactos: [] };
const OPTIONS = { suppliers: [SUPPLIER], products: [], saleTypes: [] };
// Compra de $1.000 (2 bultos a $500) con $200 de seña: suma $800 a la cuenta.
const BLOCK = {
  supplier: SUPPLIER,
  hasSign: true,
  sign: '200',
  items: [{ producto: { id: 1, label: 'Tomate' }, cantidad_producto: '2', tipo_venta: null, precio: '500' }],
};

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
});

const valueOf = (label) => screen.getByText(label).parentElement.nextSibling.textContent;

test('una compra nueva suma a la cuenta el importe menos la seña', () => {
  render(<BuyBlock block={BLOCK} onChange={jest.fn()} options={OPTIONS} />);

  expect(valueOf('Saldo actual')).toBe('$5.000,00');
  expect(valueOf('Saldo después de la compra')).toBe('$5.800,00');
});

test('al editarla con el mismo proveedor suma solo la diferencia con lo que ya debía', () => {
  render(<BuyBlock block={BLOCK} onChange={jest.fn()} options={OPTIONS} previousDebt={300} />);

  expect(valueOf('Saldo después de la compra')).toBe('$5.500,00');
});

test('sin proveedor no muestra el saldo', () => {
  render(<BuyBlock block={{ ...BLOCK, supplier: null }} onChange={jest.fn()} options={OPTIONS} />);

  expect(screen.queryByText('Saldo actual')).toBeNull();
});
