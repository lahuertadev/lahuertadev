import React, { useCallback, useId } from 'react';
import { formatCurrency } from '../../../utils/currency';
import AmountInput from '../../../components/AmountInput';
import CustomInput from '../../../components/Input';
import FieldWarning from '../../../components/FieldWarning';
import RequiredMark from '../../../components/RequiredMark';
import Switch from '../../../components/Switch';
import SupplierAutocomplete from '../../../components/SupplierAutocomplete';
import EmptiesNotice from './EmptiesNotice';
import BalanceSummary from '../../proveedor/shared/BalanceSummary';
import ReadonlyField from '../../../components/ReadonlyField';
import BuyItems from './BuyItems';
import { BUY_BALANCE_HELP_TEXT, calculateBlockTotals, getExistingBuyWarning } from './buyBlockUtils';
import { getMainPhone } from '../../../utils/phone';

// Label chico en mayúsculas, mismo patrón que ya usan CustomInput/BasicSelect en el resto del sitio.
const labelCls = 'block text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider mb-1.5';

/**
 * BuyBlock — una compra a un proveedor: proveedor, importe, seña y, si se quiere, el detalle de productos.
 * La compra se carga con el importe total; el detalle de productos es opcional (interruptor al final)
 * y con él el importe se calcula. Los vacíos no se cargan acá: se registran aparte (Proveedores → Vacíos).
 * Componente controlado de la carga simple (alta y edición). La carga masiva usa BulkBuyRow.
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
}) => {
  const supplierInputId = useId();
  const { suppliers, products, saleTypes } = options;
  const { items, supplier: selectedSupplier } = block;
  const { subtotal, total } = calculateBlockTotals(block);
  // Saldo del proveedor como lo trae el listado de proveedores (al editar, el de la compra puede ser el mismo).
  const supplierBalance = selectedSupplier
    && (suppliers.find((s) => s.id === selectedSupplier.id) || selectedSupplier).cuenta_corriente;

  const updateBlock = useCallback((changes) => onChange((prev) => ({ ...prev, ...changes })), [onChange]);
  const updateItems = useCallback((updater) => onChange((prev) => ({ ...prev, items: updater(prev.items) })), [onChange]);

  const availableSuppliers = suppliers.filter(
    (s) => s.id === selectedSupplier?.id || !excludedSupplierIds.includes(s.id)
  );

  // ── Render ─────────────────────────────────────────────────────────
  return (
    <>
      {/* Sección: Datos de la compra */}
      <div className="space-y-4 mb-6">
        <h3 className="text-xl font-semibold text-on-surface border-b-2 border-border-subtle pb-2">{title}</h3>

      {/* Fila 1: Proveedor (+ Fecha en la carga simple) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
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
      {selectedSupplier && (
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

      {/* Fila 3: importe y seña, con el interruptor Sí/No de todo el sitio (como en Clientes). */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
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

      {/* Sección: Productos (solo con el detalle activado) */}
      {block.hasDetail && (
        <div className="space-y-4 mb-6">
          <h3 className="text-xl font-semibold text-on-surface border-b-2 border-border-subtle pb-2">Productos</h3>
          <BuyItems
            items={items}
            onChange={updateItems}
            products={products}
            saleTypes={saleTypes}
            errors={errors}
          />
        </div>
      )}

      {/* Total de la compra y cuenta corriente del proveedor antes → después (importe menos seña). */}
      {selectedSupplier && (
        <BalanceSummary
          className="mb-6"
          totalLabel="Total de la compra"
          total={total}
          current={supplierBalance}
          change={total - previousDebt}
          helpText={BUY_BALANCE_HELP_TEXT}
        />
      )}

      <EmptiesNotice className="mb-6" />

      {/* El detalle de productos es opcional; con él, el importe se calcula. */}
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
    </>
  );
};

export default BuyBlock;
