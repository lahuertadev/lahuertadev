import { formatDate } from '../../../utils/date';

// Lógica compartida del bloque de compra (proveedor + productos),
// usada por la carga simple (CompraForm) y la carga masiva (CompraBulkForm).

export const EMPTY_ITEM = {
  producto: null,
  cantidad_producto: '',
  tipo_venta: null,
  precio: '',
};

// hasDetail: la compra se carga con el detalle de productos (el importe se calcula);
// si no, con el importe total (amount).
export const createEmptyBlock = ({ hasDetail = false } = {}) => ({
  supplier: null,
  sign: '',
  hasDetail,
  amount: '',
  items: [{ ...EMPTY_ITEM }],
});

// Ayuda del resumen de la compra ("?" de la cuenta corriente del proveedor).
export const BUY_BALANCE_HELP_TEXT =
  'A la izquierda, el saldo actual: lo que La Huerta le debe hoy al proveedor. A la derecha, el saldo con el que queda después de esta compra.';

// Ayuda del campo Seña (un renglón).
export const SIGN_HELP_TEXT = 'Lo que ya le pagaste: se descuenta del total.';

// ── Cálculos ─────────────────────────────────────────────────────────
export const calculateItemSubtotal = (item) => {
  const quantity = parseFloat(item.cantidad_producto) || 0;
  const price = parseFloat(item.precio) || 0;
  return quantity * price;
};

// subtotal: el importe de la compra (la suma de los productos, o el total cargado a mano).
export const calculateBlockTotals = (block) => {
  const subtotal = block.hasDetail
    ? block.items.reduce((sum, item) => sum + calculateItemSubtotal(item), 0)
    : (parseFloat(block.amount) || 0);
  // Seña vacía es sin seña.
  const signValue = parseFloat(block.sign) || 0;
  return { subtotal, signValue, total: subtotal - signValue };
};

// ── Validación ───────────────────────────────────────────────────────
// Devuelve un objeto de errores con las mismas claves que usaba CompraForm
// (supplier, amount, items_empty, item_{i}_cantidad, item_{i}_precio, items_duplicated).
export const validateBlock = (block) => {
  const nextErrors = {};

  if (!block.supplier) nextErrors.supplier = 'Debe seleccionar un proveedor';

  if (!block.hasDetail) {
    if (!(parseFloat(block.amount) > 0)) nextErrors.amount = 'Debe ingresar el importe de la compra';
    return nextErrors;
  }

  const filledItems = block.items.filter((item) => item.producto !== null);

  if (filledItems.length === 0) {
    nextErrors.items_empty = 'Debe agregar al menos un producto';
    return nextErrors;
  }

  block.items.forEach((item, index) => {
    if (!item.producto) return;

    if (!item.cantidad_producto || parseFloat(item.cantidad_producto) <= 0) {
      nextErrors[`item_${index}_cantidad`] = 'Requerido';
    }

    if (!item.precio || parseFloat(item.precio) <= 0) {
      nextErrors[`item_${index}_precio`] = 'Requerido';
    }
  });

  const productIds = filledItems.map((item) => item.producto.id);
  if (new Set(productIds).size !== productIds.length) {
    nextErrors.items_duplicated = 'No se puede agregar el mismo producto más de una vez';
  }

  return nextErrors;
};

// ── Compra existente en la fecha ─────────────────────────────────────
export const getExistingBuyWarning = (date) =>
  `Ya hay una compra cargada para este proveedor el ${formatDate(date)}.`;

// ── Payload ──────────────────────────────────────────────────────────
// Arma la compra en el formato que espera el backend (sin la fecha,
// que la agrega cada formulario): con el importe total o con los productos, nunca los dos.
export const buildBuyPayload = (block) => {
  const { signValue } = calculateBlockTotals(block);

  if (!block.hasDetail) {
    return { proveedor: block.supplier.id, senia: signValue, importe: parseFloat(block.amount) || 0 };
  }

  const filledItems = block.items.filter((item) => item.producto !== null);

  return {
    proveedor: block.supplier.id,
    senia: signValue,
    items: filledItems.map((item) => {
      const quantity = parseFloat(item.cantidad_producto) || 1;
      const boxPrice = parseFloat(item.precio) || 0;
      const unitPrice = quantity > 0 ? boxPrice / quantity : 0;

      return {
        producto: item.producto.id,
        tipo_venta: item.tipo_venta ?? null,
        cantidad_producto: quantity,
        precio_bulto: boxPrice,
        precio_unitario: parseFloat(unitPrice.toFixed(2)),
      };
    }),
  };
};
