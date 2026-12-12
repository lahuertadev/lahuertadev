import React, { useCallback, useEffect } from 'react';
import useMediaQuery from '@mui/material/useMediaQuery';
import TextField from '@mui/material/TextField';
import IconButton from '@mui/material/IconButton';
import DeleteIcon from '@mui/icons-material/DeleteOutline';
import AddCircleOutlineIcon from '@mui/icons-material/AddCircleOutline';
import { formatCurrency } from '../../../utils/currency';
import AmountInput from '../../../components/AmountInput';
import BasicSelect from '../../../components/Select';
import ProductAutocomplete from '../../../components/ProductAutocomplete';
import { EMPTY_ITEM, calculateItemSubtotal } from './buyBlockUtils';

// Línea con producto, cantidad y precio cargados.
export const isItemComplete = (item) =>
  Boolean(item?.producto) && parseFloat(item.cantidad_producto) > 0 && parseFloat(item.precio) > 0;

const mobileLabelCls = 'block text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider mb-1';

/**
 * BuyItems — detalle de productos de una compra (opcional): producto, cantidad, tipo de venta y precio.
 * Con el detalle, el importe de la compra se calcula con los subtotales. Al completar la última línea
 * se agrega otra vacía. En mobile cada línea es una tarjeta. Lo usan la carga simple y la masiva.
 *
 * Props:
 *   items     — líneas ({ producto, cantidad_producto, tipo_venta, precio }, ver EMPTY_ITEM)
 *   onChange  — (updater: prevItems => nextItems) => void
 *   products  — productos para el selector
 *   saleTypes — tipos de venta
 *   errors    — errores del bloque (items_empty, items_duplicated, item_{i}_cantidad, item_{i}_precio)
 *   idPrefix  — prefijo de los ids de los selectores (la carga masiva tiene varios detalles en pantalla)
 *   title     — texto opcional a la izquierda de "Agregar línea"
 */
const BuyItems = ({ items, onChange, products, saleTypes, errors = {}, idPrefix = '', title = null }) => {
  const isMobile = useMediaQuery('(max-width:600px)');

  const addItem = () => onChange((prev) => [...prev, { ...EMPTY_ITEM }]);

  const removeItem = (index) => onChange((prev) => prev.filter((_, i) => i !== index));

  const updateItem = (index, field, value) => {
    onChange((prev) => {
      const next = [...prev];
      next[index] = { ...next[index], [field]: value };
      return next;
    });
  };

  const handleProductSelect = (index, product) => {
    onChange((prev) => {
      const next = [...prev];
      next[index] = product ? { ...next[index], producto: product } : { ...EMPTY_ITEM };
      return next;
    });
  };

  // Un producto no puede repetirse dentro de la misma compra: se saca del selector de las otras filas.
  const getAvailableProducts = (currentIndex) => {
    const selectedIds = items
      .filter((_, i) => i !== currentIndex)
      .map((item) => item.producto?.id)
      .filter(Boolean);

    return products.filter((p) => !selectedIds.includes(p.id));
  };

  // ── Auto-agregar fila ──────────────────────────────────────────────
  const appendEmptyItem = useCallback(() => onChange((prev) => [...prev, { ...EMPTY_ITEM }]), [onChange]);

  useEffect(() => {
    if (isItemComplete(items[items.length - 1])) appendEmptyItem();
  }, [items, appendEmptyItem]);

  const saleTypeValue = (item) =>
    item.tipo_venta
      ? { name: saleTypes.find((st) => st.id === item.tipo_venta)?.descripcion, value: item.tipo_venta }
      : null;
  const saleTypeOptions = saleTypes.map((st) => ({ name: st.descripcion, value: st.id }));

  const itemSubtotal = (item) =>
    item.producto && parseFloat(item.precio) > 0 ? formatCurrency(calculateItemSubtotal(item)) : '—';

  return (
    <div data-tour="buy-items" data-tour-complete={isItemComplete(items[0])}>
      <div className={`flex items-center gap-2 mb-2 ${title ? 'justify-between' : 'justify-end'}`}>
        {title && <span className="text-[0.6875rem] font-bold uppercase tracking-wider text-on-surface-muted">{title}</span>}
        <button
          type="button"
          onClick={addItem}
          className="flex items-center gap-1 bg-transparent border-none text-blue-lahuerta text-sm font-medium cursor-pointer hover:underline hover:underline-offset-2 focus:outline-none"
          style={{ background: 'transparent', boxShadow: 'none' }}
        >
          <AddCircleOutlineIcon fontSize="small" /> Agregar línea
        </button>
      </div>

      {isMobile ? (
        <div className="space-y-3">
          {items.map((item, index) => (
            <div key={index} className="border border-border-subtle rounded-lg p-3 bg-surface-card space-y-3">
              <div className="flex items-center justify-between">
                <span className={mobileLabelCls}>Producto {index + 1}</span>
                {items.length > 1 && (
                  <IconButton size="small" onClick={() => removeItem(index)} color="error" aria-label={`Quitar producto ${index + 1}`}>
                    <DeleteIcon fontSize="small" />
                  </IconButton>
                )}
              </div>

              <div>
                <label className={mobileLabelCls} htmlFor={`${idPrefix}producto_${index}`}>Producto</label>
                <ProductAutocomplete
                  id={`${idPrefix}producto_${index}`}
                  products={getAvailableProducts(index)}
                  value={item.producto}
                  onChange={(product) => handleProductSelect(index, product)}
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className={mobileLabelCls}>Cantidad</label>
                  <TextField
                    type="number"
                    size="small"
                    fullWidth
                    inputProps={{ min: 0, step: 0.01 }}
                    value={item.cantidad_producto}
                    onChange={(e) => updateItem(index, 'cantidad_producto', e.target.value)}
                    error={Boolean(errors[`item_${index}_cantidad`])}
                  />
                </div>
                <BasicSelect
                  label="Tipo venta"
                  name={`${idPrefix}tipo_venta_${index}`}
                  value={saleTypeValue(item)}
                  options={saleTypeOptions}
                  onChange={(e) => updateItem(index, 'tipo_venta', e.target.value?.value ?? null)}
                  placeholder="Elegir"
                />
              </div>

              <div>
                <label className={mobileLabelCls}>Precio</label>
                <AmountInput
                  name={`${idPrefix}precio_${index}`}
                  value={item.precio}
                  onChange={(raw) => updateItem(index, 'precio', raw)}
                  hasError={Boolean(errors[`item_${index}_precio`])}
                />
              </div>

              <div className="flex justify-between items-center pt-2 border-t border-border-subtle">
                <span className={mobileLabelCls + ' mb-0'}>Subtotal</span>
                <span className="font-semibold text-on-surface">{itemSubtotal(item)}</span>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="bg-surface-low text-on-surface">
                <th className="border border-border-subtle px-2 py-2 text-center w-12">#</th>
                <th className="border border-border-subtle px-2 py-2 text-center">Producto</th>
                <th className="border border-border-subtle px-2 py-2 text-center w-28">Cantidad</th>
                <th className="border border-border-subtle px-2 py-2 text-center w-36">Tipo venta</th>
                <th className="border border-border-subtle px-2 py-2 text-center w-32">Precio</th>
                <th className="border border-border-subtle px-2 py-2 text-center w-28">Subtotal</th>
                <th className="border border-border-subtle px-2 py-2 w-10"></th>
              </tr>
            </thead>
            <tbody>
              {items.map((item, index) => (
                <tr key={index} className="hover:bg-surface-low">
                  <td className="border border-border-subtle px-2 py-1 text-center text-on-surface-muted">{index + 1}</td>

                  <td className="border border-border-subtle px-2 py-1 align-middle" style={{ minWidth: 200 }}>
                    <ProductAutocomplete
                      id={`${idPrefix}producto_${index}`}
                      products={getAvailableProducts(index)}
                      value={item.producto}
                      onChange={(product) => handleProductSelect(index, product)}
                    />
                  </td>

                  <td className="border border-border-subtle px-2 py-1">
                    <TextField
                      type="number"
                      size="small"
                      fullWidth
                      inputProps={{ min: 0, step: 0.01 }}
                      value={item.cantidad_producto}
                      onChange={(e) => updateItem(index, 'cantidad_producto', e.target.value)}
                      error={Boolean(errors[`item_${index}_cantidad`])}
                      sx={{ '& input': { textAlign: 'right' } }}
                    />
                  </td>

                  <td className="border border-border-subtle px-2 py-1">
                    <BasicSelect
                      name={`${idPrefix}tipo_venta_${index}`}
                      value={saleTypeValue(item)}
                      options={saleTypeOptions}
                      onChange={(e) => updateItem(index, 'tipo_venta', e.target.value?.value ?? null)}
                      placeholder="Elegir"
                    />
                  </td>

                  <td className="border border-border-subtle px-2 py-1">
                    <AmountInput
                      name={`${idPrefix}precio_${index}`}
                      value={item.precio}
                      onChange={(raw) => updateItem(index, 'precio', raw)}
                      hasError={Boolean(errors[`item_${index}_precio`])}
                    />
                  </td>

                  <td className="border border-border-subtle px-2 py-1 text-right font-medium text-on-surface">{itemSubtotal(item)}</td>

                  <td className="border border-border-subtle px-1 py-1 text-center">
                    {items.length > 1 && (
                      <IconButton size="small" onClick={() => removeItem(index)} color="error" aria-label={`Quitar producto ${index + 1}`}>
                        <DeleteIcon fontSize="small" />
                      </IconButton>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {(errors.items_empty || errors.items_duplicated) && (
        <div className="mt-2">
          {errors.items_empty && <p className="text-red-500 text-sm">{errors.items_empty}</p>}
          {errors.items_duplicated && <p className="text-red-500 text-sm">{errors.items_duplicated}</p>}
        </div>
      )}
    </div>
  );
};

export default BuyItems;
