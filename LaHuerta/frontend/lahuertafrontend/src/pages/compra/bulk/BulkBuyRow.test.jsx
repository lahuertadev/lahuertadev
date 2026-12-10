import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import BulkBuyRow from './BulkBuyRow';

const SUPPLIER = { id: 7, label: 'Ricardo', nombre: 'Ricardo', puesto: 27, cuenta_corriente: '5000.00', contactos: [] };
const OPTIONS = { suppliers: [SUPPLIER], products: [], saleTypes: [] };
const ITEMS = [{ producto: { id: 1, label: 'Tomate' }, cantidad_producto: '2', tipo_venta: null, precio: '500' }];
// Compra de $1.000 con $200 de seña: suma $800 a la cuenta.
const TOTAL_ONLY_BLOCK = { supplier: SUPPLIER, hasSign: true, sign: '200', hasDetail: false, amount: '1000', items: ITEMS };
const DETAIL_BLOCK = { ...TOTAL_ONLY_BLOCK, hasDetail: true, amount: '' };

const entryOf = (block, extra = {}) => ({ key: 1, block, savedBuy: null, serverErrors: [], ...extra });

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
});

const renderRow = (props) =>
  render(
    <table>
      <tbody>
        <BulkBuyRow position={1} layout="row" onChange={jest.fn()} options={OPTIONS} {...props} />
      </tbody>
    </table>
  );

const renderCard = (props) =>
  render(<BulkBuyRow position={1} layout="card" onChange={jest.fn()} options={OPTIONS} {...props} />);

describe('tarjeta (mobile)', () => {
  test('sin detalle se carga el importe; el resumen muestra el total y la cuenta corriente antes → después', () => {
    renderCard({ entry: entryOf(TOTAL_ONLY_BLOCK) });

    const card = screen.getByTestId('bulk-buy-card');
    expect(card.querySelector('input[name="importe_1"]')).not.toBeDisabled();
    expect(screen.getByRole('checkbox', { name: '¿Cargar detalle de productos?' })).not.toBeChecked();
    expect(screen.queryByText('Agregar línea')).toBeNull();
    expect(screen.getByText('Total de la compra')).toBeInTheDocument();
    expect(screen.getByTestId('balance-summary-total').textContent).toBe('$800,00');
    expect(screen.getByTestId('balance-summary-current').textContent).toBe('$5.000,00');
    expect(screen.getByTestId('balance-summary-after').textContent).toBe('$5.800,00');
  });

  test('con el detalle el importe se calcula con los productos y queda bloqueado', () => {
    renderCard({ entry: entryOf(DETAIL_BLOCK) });

    const amount = screen.getByTestId('bulk-buy-card').querySelector('input[name="importe_1"]');
    expect(amount).toBeDisabled();
    expect(amount.value).toBe('1.000');
    expect(screen.getByText(/Agregar línea/)).toBeInTheDocument();
  });

  test('el interruptor activa el detalle de productos', () => {
    const onChange = jest.fn();
    renderCard({ entry: entryOf(TOTAL_ONLY_BLOCK), onChange });

    fireEvent.click(screen.getByRole('checkbox', { name: '¿Cargar detalle de productos?' }));

    const updater = onChange.mock.calls[onChange.mock.calls.length - 1][0];
    expect(updater(TOTAL_ONLY_BLOCK).hasDetail).toBe(true);
  });

  test('muestra los errores que devolvió el servidor', () => {
    renderCard({ entry: entryOf(TOTAL_ONLY_BLOCK, { serverErrors: ['Importe: Requerido'] }) });

    expect(screen.getByText('Importe: Requerido')).toBeInTheDocument();
  });
});

describe('fila de la tabla (web)', () => {
  test('muestra el total y la cuenta corriente; el botón de detalle abre los productos', () => {
    const onChange = jest.fn();
    renderRow({ entry: entryOf(TOTAL_ONLY_BLOCK), onChange });

    expect(screen.getByText('$800,00')).toBeInTheDocument();
    expect(screen.getByText('$5.800,00')).toBeInTheDocument();
    expect(screen.queryByText(/Detalle de productos ·/)).toBeNull();

    fireEvent.click(screen.getByRole('button', { name: 'Detalle de productos' }));
    const updater = onChange.mock.calls[onChange.mock.calls.length - 1][0];
    expect(updater(TOTAL_ONLY_BLOCK).hasDetail).toBe(true);
  });

  test('con el detalle activado muestra los productos debajo de la fila', () => {
    renderRow({ entry: entryOf(DETAIL_BLOCK) });

    expect(screen.getByText('Detalle de productos · el importe se calcula con estas líneas')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Detalle de productos' })).toHaveAttribute('aria-pressed', 'true');
  });

  test('sin proveedor no muestra la cuenta corriente', () => {
    renderRow({ entry: entryOf({ ...TOTAL_ONLY_BLOCK, supplier: null, amount: '', sign: '' }) });

    expect(screen.getAllByText('—')).toHaveLength(2);
  });

  test('Quitar llama a onRemove; sin onRemove no hay botón', () => {
    const onRemove = jest.fn();
    const { unmount } = renderRow({ entry: entryOf(TOTAL_ONLY_BLOCK), onRemove });

    fireEvent.click(screen.getByRole('button', { name: 'Quitar proveedor' }));
    expect(onRemove).toHaveBeenCalled();

    unmount();
    renderRow({ entry: entryOf(TOTAL_ONLY_BLOCK) });
    expect(screen.queryByRole('button', { name: 'Quitar proveedor' })).toBeNull();
  });

  test('una compra ya guardada se muestra en verde y sin campos', () => {
    renderRow({ entry: entryOf(TOTAL_ONLY_BLOCK, { savedBuy: { id: 42, importe: '800.00', proveedor: { nombre: 'Ricardo' } } }) });

    expect(screen.getByText('Compra #00000042 guardada')).toBeInTheDocument();
    expect(screen.queryByRole('textbox')).toBeNull();
  });
});
