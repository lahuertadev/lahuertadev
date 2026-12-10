import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import BuyBlock from './BuyBlock';

const SUPPLIER = { id: 7, label: 'Ricardo', nombre: 'Ricardo', puesto: 27, cuenta_corriente: '5000.00', contactos: [] };
const OPTIONS = { suppliers: [SUPPLIER], products: [], saleTypes: [] };
const ITEMS = [{ producto: { id: 1, label: 'Tomate' }, cantidad_producto: '2', tipo_venta: null, precio: '500' }];
// Compra de $1.000 con $200 de seña: suma $800 a la cuenta.
const TOTAL_ONLY_BLOCK = { supplier: SUPPLIER, hasSign: true, sign: '200', hasDetail: false, amount: '1000', items: ITEMS };
// La misma compra con el detalle de productos (2 bultos a $500).
const DETAIL_BLOCK = { ...TOTAL_ONLY_BLOCK, hasDetail: true, amount: '' };

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
});

const summary = () => ({
  total: screen.getByTestId('balance-summary-total').textContent,
  current: screen.getByTestId('balance-summary-current').textContent,
  after: screen.getByTestId('balance-summary-after').textContent,
});

describe('BuyBlock', () => {
  test('sin detalle se carga el importe y no se muestran los productos', () => {
    render(<BuyBlock block={TOTAL_ONLY_BLOCK} onChange={jest.fn()} options={OPTIONS} />);

    expect(screen.getByText('Importe')).toBeInTheDocument();
    expect(screen.queryByText('Productos')).toBeNull();
    expect(screen.getByRole('checkbox', { name: '¿Cargar detalle de productos?' })).not.toBeChecked();
  });

  test('el resumen muestra el total y la cuenta corriente antes y después (importe menos seña)', () => {
    render(<BuyBlock block={TOTAL_ONLY_BLOCK} onChange={jest.fn()} options={OPTIONS} />);

    expect(screen.getByText('Total de la compra')).toBeInTheDocument();
    expect(summary()).toEqual({ total: '$800,00', current: '$5.000,00', after: '$5.800,00' });
  });

  test('al editarla con el mismo proveedor suma solo la diferencia con lo que ya debía', () => {
    render(<BuyBlock block={TOTAL_ONLY_BLOCK} onChange={jest.fn()} options={OPTIONS} previousDebt={300} />);

    expect(summary().after).toBe('$5.500,00');
  });

  test('con el detalle activado muestra los productos y el importe se calcula', () => {
    render(<BuyBlock block={DETAIL_BLOCK} onChange={jest.fn()} options={OPTIONS} />);

    expect(screen.getByText('Productos')).toBeInTheDocument();
    expect(screen.getByText('Importe').parentElement.nextSibling.textContent).toBe('$1.000,00');
    expect(summary().total).toBe('$800,00');
  });

  test('el interruptor activa el detalle de productos', () => {
    const onChange = jest.fn();
    render(<BuyBlock block={TOTAL_ONLY_BLOCK} onChange={onChange} options={OPTIONS} />);

    fireEvent.click(screen.getByRole('checkbox', { name: '¿Cargar detalle de productos?' }));

    const updater = onChange.mock.calls[onChange.mock.calls.length - 1][0];
    expect(updater(TOTAL_ONLY_BLOCK).hasDetail).toBe(true);
  });

  test('sin proveedor no muestra el resumen', () => {
    render(<BuyBlock block={{ ...TOTAL_ONLY_BLOCK, supplier: null }} onChange={jest.fn()} options={OPTIONS} />);

    expect(screen.queryByTestId('balance-summary')).toBeNull();
  });
});
