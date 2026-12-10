import { buildBuyPayload, calculateBlockTotals, createEmptyBlock, validateBlock } from './buyBlockUtils';

const SUPPLIER = { id: 7 };
const ITEM = { producto: { id: 1 }, cantidad_producto: '2', tipo_venta: null, precio: '500' };

const totalOnly = (changes = {}) => ({ ...createEmptyBlock(), supplier: SUPPLIER, amount: '1000', ...changes });
const withDetail = (changes = {}) => ({ ...createEmptyBlock({ hasDetail: true }), supplier: SUPPLIER, items: [ITEM], ...changes });

describe('createEmptyBlock', () => {
  test('por defecto la compra se carga solo con el total', () => {
    expect(createEmptyBlock()).toMatchObject({ hasDetail: false, amount: '' });
  });

  test('puede arrancar con el detalle de productos (carga masiva)', () => {
    expect(createEmptyBlock({ hasDetail: true }).hasDetail).toBe(true);
  });
});

describe('calculateBlockTotals', () => {
  test('sin detalle el importe es el cargado y la seña se descuenta del total', () => {
    expect(calculateBlockTotals(totalOnly({ hasSign: true, sign: '200' }))).toEqual({ subtotal: 1000, signValue: 200, total: 800 });
  });

  test('con detalle el importe es la suma de los productos, aunque haya un importe cargado', () => {
    expect(calculateBlockTotals(withDetail({ amount: '9999' })).subtotal).toBe(1000);
  });
});

describe('validateBlock', () => {
  test('sin detalle pide el importe', () => {
    expect(validateBlock(totalOnly({ amount: '' })).amount).toBe('Debe ingresar el importe de la compra');
    expect(validateBlock(totalOnly({ amount: '0' })).amount).toBeDefined();
  });

  test('sin detalle con importe no pide productos', () => {
    expect(validateBlock(totalOnly())).toEqual({});
  });

  test('con detalle pide al menos un producto', () => {
    expect(validateBlock(withDetail({ items: [{ ...ITEM, producto: null }] })).items_empty).toBeDefined();
  });
});

describe('buildBuyPayload', () => {
  test('sin detalle manda el importe y no los productos', () => {
    expect(buildBuyPayload(totalOnly({ hasSign: true, sign: '200', items: [ITEM] }))).toEqual({
      proveedor: 7, senia: 200, importe: 1000,
    });
  });

  test('con detalle manda los productos y no el importe', () => {
    const payload = buildBuyPayload(withDetail({ amount: '9999' }));

    expect(payload).not.toHaveProperty('importe');
    expect(payload.items).toEqual([
      { producto: 1, tipo_venta: null, cantidad_producto: 2, precio_bulto: 500, precio_unitario: 250 },
    ]);
  });
});
