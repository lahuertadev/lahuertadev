import React, { useCallback, useEffect, useId } from 'react';
import useMediaQuery from '@mui/material/useMediaQuery';
import TextField from '@mui/material/TextField';
import IconButton from '@mui/material/IconButton';
import DeleteIcon from '@mui/icons-material/DeleteOutline';
import AddCircleOutlineIcon from '@mui/icons-material/AddCircleOutline';
import { formatCurrency } from '../../../utils/currency';
import AmountInput from '../../../components/AmountInput';
import CustomInput from '../../../components/Input';
import BasicSelect from '../../../components/Select';
import CountUp from '../../../components/CountUp';
import FieldWarning from '../../../components/FieldWarning';
import RequiredMark from '../../../components/RequiredMark';
import Switch from '../../../components/Switch';
import SupplierAutocomplete from '../../../components/SupplierAutocomplete';
import ProductAutocomplete from '../../../components/ProductAutocomplete';
import EmptiesNotice from './EmptiesNotice';
import BalancePreview from '../../proveedor/shared/BalancePreview';
import BalanceSummary from '../../proveedor/shared/BalanceSummary';
import ReadonlyField from '../../../components/ReadonlyField';
import { EMPTY_ITEM, calculateItemSubtotal, calculateBlockTotals, getExistingBuyWarning } from './buyBlockUtils';
import { getMainPhone } from '../../../utils/phone';

// Línea con producto, cantidad y precio cargados.
const isItemComplete = (item) =>
  Boolean(item?.producto) && parseFloat(item.cantidad_producto) > 0 && parseFloat(item.precio) > 0;

// Label chico en mayúsculas, mismo patrón que ya usan CustomInput/BasicSelect en el resto del sitio.
const labelCls = 'block text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider mb-1.5';
const mobileLabelCls = 'block text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider mb-1';

/**
 * BuyBlock — una compra a un proveedor: proveedor, importe, seña y, si se quiere, el detalle de productos.
 * En la carga simple la compra se carga con el importe total; el detalle de productos es opcional
 * (interruptor al final) y con él el importe se calcula. La carga masiva siempre usa el detalle.
 * Los vacíos no se cargan acá: se registran aparte (Proveedores → Vacíos).
 * Componente controlado, compartido por la carga simple y la carga masiva.
 *
 * Props:
 *   block               — { supplier, hasSign, sign, hasDetail, amount, items } (ver createEmptyBlock)
 *   onChange            — (updater: prevBlock => nextBlock) => void
 *   options             — { suppliers, products, saleTypes } (ver useBuyOptions)
 *   errors              — errores de validación del bloque (ver validateBlock)
 *   excludedSupplierIds — proveedores que no se ofrecen en el selector (ya elegidos en otro bloque)
 *   title               — título de la primera sección
 *   dateField           — nodo opcional que se renderiza al lado del proveedor (ej. la fecha en la carga simple)
 *   existingBuyDate     — fecha en la que el proveedor elegido ya tiene otra compra (muestra un aviso, no bloquea)
 *   previousDebt        — deuda de la compra que ya está en la cuenta corriente del proveedor elegido
 *                         (al editarla sin cambiar el proveedor); el saldo después suma solo la diferencia
 *   compact             — versión para la carga masiva: sin título de la primera sección, títulos de
 *                         sección chicos y sin los datos del proveedor (los muestra la card que lo contiene)
 */
const BuyBlock = ({
  block,
  onChange,
  options,
  errors = {},
  excludedSupplierIds = [],
  title = 'Datos de la compra',
  dateField = null,
  existingBuyDate = null,
  previousDebt = 0,
  compact = false,
}) => {
  const isMobile = useMediaQuery('(max-width:600px)');
  // Un id por bloque: la carga masiva tiene varios selectores de proveedor en la misma pantalla.
  const supplierInputId = useId();
  const { suppliers, products, saleTypes } = options;
  const { items, supplier: selectedSupplier } = block;
  const { subtotal, signValue, total } = calculateBlockTotals(block);
  // Saldo del proveedor como lo trae el listado de proveedores (al editar, el de la compra puede ser el mismo).
  const supplierBalance = selectedSupplier
    && (suppliers.find((s) => s.id === selectedSupplier.id) || selectedSupplier).cuenta_corriente;

  const updateBlock = useCallback((changes) => onChange((prev) => ({ ...prev, ...changes })), [onChange]);
  const updateItems = useCallback((updater) => onChange((prev) => ({ ...prev, items: updater(prev.items) })), [onChange]);

  // ── Helpers de items ───────────────────────────────────────────────
  const addItem = () => updateItems((prev) => [...prev, { ...EMPTY_ITEM }]);

  const removeItem = (index) => updateItems((prev) => prev.filter((_, i) => i !== index));

  const updateItem = (index, field, value) => {
    updateItems((prev) => {
      const next = [...prev];
      next[index] = { ...next[index], [field]: value };
      return next;
    });
  };

  const handleProductSelect = (index, product) => {
    updateItems((prev) => {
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

  const availableSuppliers = suppliers.filter(
    (s) => s.id === selectedSupplier?.id || !excludedSupplierIds.includes(s.id)
  );

  // ── Auto-agregar fila ──────────────────────────────────────────────
  useEffect(() => {
    if (isItemComplete(items[items.length - 1])) {
      updateItems((prev) => [...prev, { ...EMPTY_ITEM }]);
    }
  }, [items, updateItems]);

  // ── Render ─────────────────────────────────────────────────────────
  const sectionTitle = (text, action = null) =>
    compact ? (
      <div className="flex items-center justify-between gap-2">
        <h4 className="text-[0.6875rem] font-bold uppercase tracking-wider text-on-surface-muted">{text}</h4>
        {action}
      </div>
    ) : (
      <h3 className="text-xl font-semibold text-on-surface border-b-2 border-border-subtle pb-2">{text}</h3>
    );

  const addItemButton = (
    <button
      type="button"
      onClick={addItem}
      className="flex items-center gap-1 bg-transparent border-none text-blue-lahuerta text-sm font-medium cursor-pointer hover:underline hover:underline-offset-2 focus:outline-none"
      style={{ background: 'transparent', boxShadow: 'none' }}
    >
      <AddCircleOutlineIcon fontSize="small" /> Agregar línea
    </button>
  );

  return (
    <>
      {/* Sección: Datos de la compra */}
      <div className={compact ? 'mb-5' : 'space-y-4 mb-6'}>
        {!compact && sectionTitle(title)}

      {/* Fila 1: Proveedor (+ Fecha en la carga simple) */}
      <div className={`grid grid-cols-1 md:grid-cols-3 gap-4 ${compact ? 'mb-3' : 'mb-4'}`}>
        <div
          className={dateField ? 'md:col-span-2' : 'md:col-span-3'}
          data-tour="buy-supplier"
          data-tour-complete={Boolean(selectedSupplier)}
        >
          <label htmlFor={supplierInputId} className={labelCls}>Proveedor<RequiredMark /></label>
          <SupplierAutocomplete
            id={supplierInputId}
            suppliers={availableSuppliers}
            value={selectedSupplier || null}
            onChange={(supplier) => updateBlock({ supplier })}
            hasError={Boolean(errors.supplier)}
            required
          />
          {errors.supplier && <p className="mt-1 text-xs text-red-500">{errors.supplier}</p>}
          {existingBuyDate && (
            <FieldWarning>{getExistingBuyWarning(existingBuyDate)} Podés guardarla igual.</FieldWarning>
          )}
        </div>

        {dateField && <div>{dateField}</div>}
      </div>

      {/* Fila 2: Datos del proveedor (solo cuando está seleccionado) */}
      {selectedSupplier && !compact && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
          <div>
            <CustomInput
              readOnly
              label="Mercado"
              name="supplierMercado"
              value={selectedSupplier.mercado?.descripcion || ''}
              onChange={() => {}}
            />
          </div>
          <div>
            <CustomInput
              readOnly
              label="Puesto"
              name="supplierPuesto"
              value={selectedSupplier.puesto || ''}
              onChange={() => {}}
            />
          </div>
          <div>
            <CustomInput
              readOnly
              label="Contacto"
              name="supplierContacto"
              value={getMainPhone(selectedSupplier.contactos)}
              onChange={() => {}}
            />
          </div>
        </div>
      )}

      {/* Fila 3: importe (en la carga simple) y seña, con el interruptor Sí/No de todo el sitio (como en Clientes). */}
      <div className={`grid grid-cols-1 md:grid-cols-3 gap-4 ${compact ? '' : 'mb-6'}`}>
        {!compact && (
          <div data-tour="buy-amount" data-tour-complete={subtotal > 0}>
            {block.hasDetail ? (
              <ReadonlyField label="Importe" value={formatCurrency(subtotal)} helpText="Se calcula con el detalle de productos." />
            ) : (
              <div className="flex flex-col gap-1">
                <label className={labelCls}>Importe<RequiredMark /></label>
                <AmountInput
                  name="importe"
                  value={block.amount}
                  onChange={(raw) => updateBlock({ amount: raw })}
                  hasError={Boolean(errors.amount)}
                />
                {errors.amount && <p className="mt-1 text-xs text-red-500">{errors.amount}</p>}
              </div>
            )}
          </div>
        )}

        <div className="flex flex-col gap-1" data-tour="buy-sign">
          <label className={labelCls}>¿Se dejó seña?</label>
          <div className="flex items-center justify-between h-11 bg-surface-low/50 px-4 rounded-lg">
            <span className="text-sm font-medium text-on-surface-muted">{block.hasSign ? 'Sí' : 'No'}</span>
            <Switch
              checked={block.hasSign}
              ariaLabel="¿Se dejó seña?"
              onChange={(checked) => updateBlock({ hasSign: checked, ...(!checked && { sign: '' }) })}
            />
          </div>
        </div>

        {block.hasSign && (
          <div className="flex flex-col gap-1">
            <label className={labelCls}>Importe señado</label>
            <AmountInput
              name="senia"
              value={block.sign}
              onChange={(raw) => updateBlock({ sign: raw })}
            />
          </div>
        )}
      </div>

      </div>{/* fin sección Datos de la compra */}

      {/* Sección: Productos (en la carga simple, solo con el detalle activado) */}
      {block.hasDetail && (
      <div className="space-y-4 mb-6">
        {sectionTitle('Productos', compact ? addItemButton : null)}

      {/* Tabla de productos */}
      <div className="mb-4" data-tour="buy-items" data-tour-complete={isItemComplete(items[0])}>
        {!compact && <div className="flex items-center justify-end mb-2">{addItemButton}</div>}

        {isMobile ? (
          <div className="space-y-3">
            {items.map((item, index) => (
              <div key={index} className="border border-border-subtle rounded-lg p-3 bg-surface-card space-y-3">
                <div className="flex items-center justify-between">
                  <span className={mobileLabelCls}>Producto {index + 1}</span>
                  {items.length > 1 && (
                    <IconButton size="small" onClick={() => removeItem(index)} color="error">
                      <DeleteIcon fontSize="small" />
                    </IconButton>
                  )}
                </div>

                <div>
                  <label className={mobileLabelCls} htmlFor={`producto_${index}`}>Producto</label>
                  <ProductAutocomplete
                    id={`producto_${index}`}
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
                    name={`tipo_venta_${index}`}
                    value={
                      item.tipo_venta
                        ? { name: saleTypes.find((st) => st.id === item.tipo_venta)?.descripcion, value: item.tipo_venta }
                        : null
                    }
                    options={saleTypes.map((st) => ({ name: st.descripcion, value: st.id }))}
                    onChange={(e) => updateItem(index, 'tipo_venta', e.target.value?.value ?? null)}
                    placeholder="Elegir"
                  />
                </div>

                <div>
                  <label className={mobileLabelCls}>Precio</label>
                  <AmountInput
                    name={`precio_${index}`}
                    value={item.precio}
                    onChange={(raw) => updateItem(index, 'precio', raw)}
                    hasError={Boolean(errors[`item_${index}_precio`])}
                  />
                </div>

                <div className="flex justify-between items-center pt-2 border-t border-border-subtle">
                  <span className={mobileLabelCls + ' mb-0'}>Subtotal</span>
                  <span className="font-semibold text-on-surface">
                    {item.producto && parseFloat(item.precio) > 0
                      ? formatCurrency(calculateItemSubtotal(item))
                      : '—'}
                  </span>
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
                  <td className="border border-border-subtle px-2 py-1 text-center text-on-surface-muted">
                    {index + 1}
                  </td>

                  {/* Producto */}
                  <td className="border border-border-subtle px-2 py-1 align-middle" style={{ minWidth: 200 }}>
                    <ProductAutocomplete
                      id={`producto_${index}`}
                      products={getAvailableProducts(index)}
                      value={item.producto}
                      onChange={(product) => handleProductSelect(index, product)}
                    />
                  </td>

                  {/* Cantidad */}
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

                  {/* Tipo venta */}
                  <td className="border border-border-subtle px-2 py-1">
                    <BasicSelect
                      name={`tipo_venta_${index}`}
                      value={
                        item.tipo_venta
                          ? { name: saleTypes.find((st) => st.id === item.tipo_venta)?.descripcion, value: item.tipo_venta }
                          : null
                      }
                      options={saleTypes.map((st) => ({ name: st.descripcion, value: st.id }))}
                      onChange={(e) => updateItem(index, 'tipo_venta', e.target.value?.value ?? null)}
                      placeholder="Elegir"
                    />
                  </td>

                  {/* Precio */}
                  <td className="border border-border-subtle px-2 py-1">
                    <AmountInput
                      name={`precio_${index}`}
                      value={item.precio}
                      onChange={(raw) => updateItem(index, 'precio', raw)}
                      hasError={Boolean(errors[`item_${index}_precio`])}
                    />
                  </td>

                  {/* Subtotal */}
                  <td className="border border-border-subtle px-2 py-1 text-right font-medium text-on-surface">
                    {item.producto && parseFloat(item.precio) > 0
                      ? formatCurrency(calculateItemSubtotal(item))
                      : '—'}
                  </td>

                  {/* Eliminar */}
                  <td className="border border-border-subtle px-1 py-1 text-center">
                    {items.length > 1 && (
                      <IconButton size="small" onClick={() => removeItem(index)} color="error">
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
            {errors.items_empty && (
              <p className="text-red-500 text-sm">{errors.items_empty}</p>
            )}
            {errors.items_duplicated && (
              <p className="text-red-500 text-sm">{errors.items_duplicated}</p>
            )}
          </div>
        )}

        {/* Totales (carga masiva) */}
        {compact && (
        <div className="flex justify-end mt-3 pr-10">
          <div className="text-right space-y-1">
            {signValue > 0 && (
              <>
                <div>
                  <span className="text-on-surface-muted text-sm mr-4">SUBTOTAL</span>
                  <span className="text-base font-medium text-on-surface">{formatCurrency(subtotal)}</span>
                </div>
                <div>
                  <span className="text-on-surface-muted text-sm mr-4">SEÑA</span>
                  <span className="text-base font-medium text-red-500">- {formatCurrency(signValue)}</span>
                </div>
              </>
            )}
            <div>
              <span className="text-on-surface-muted text-sm mr-4">TOTAL</span>
              <CountUp value={total} className="text-xl font-bold text-on-surface" />
            </div>
          </div>
        </div>
        )}

        {/* Cuenta corriente del proveedor (carga masiva): la compra le suma el total (importe menos seña). */}
        {compact && selectedSupplier && (
          <div className="flex justify-end mt-4">
            <BalancePreview
              className="w-full md:w-2/3 lg:w-1/2"
              current={supplierBalance}
              change={total - previousDebt}
              afterLabel="Saldo después de la compra"
            />
          </div>
        )}
      </div>

      </div>
      )}{/* fin sección Productos */}

      {/* Carga simple: total de la compra y cuenta corriente del proveedor antes → después (importe menos seña). */}
      {!compact && selectedSupplier && (
        <BalanceSummary
          className="mb-6"
          totalLabel="Total de la compra"
          total={total}
          current={supplierBalance}
          change={total - previousDebt}
          helpText="A la izquierda, el saldo actual: lo que La Huerta le debe hoy al proveedor. A la derecha, el saldo con el que queda después de esta compra."
        />
      )}

      {/* En la carga masiva el aviso se muestra una sola vez, arriba de los bloques */}
      {!compact && <EmptiesNotice className="mb-6" />}

      {/* Carga simple: el detalle de productos es opcional; con él, el importe se calcula. */}
      {!compact && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
          <div className="flex flex-col gap-1" data-tour="buy-detail">
            <label className={labelCls}>¿Cargar detalle de productos?</label>
            <div className="flex items-center justify-between h-11 bg-surface-low/50 px-4 rounded-lg">
              <span className="text-sm font-medium text-on-surface-muted">{block.hasDetail ? 'Sí' : 'No'}</span>
              <Switch
                checked={block.hasDetail}
                ariaLabel="¿Cargar detalle de productos?"
                onChange={(checked) => updateBlock({ hasDetail: checked })}
              />
            </div>
            <p className="text-xs text-on-surface-muted">Opcional. Si lo activás, el importe se calcula con los productos.</p>
          </div>
        </div>
      )}
    </>
  );
};

export default BuyBlock;
