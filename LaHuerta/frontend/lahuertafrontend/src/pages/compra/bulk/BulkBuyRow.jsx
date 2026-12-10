import React, { useCallback, useId } from 'react';
import IconButton from '@mui/material/IconButton';
import Tooltip from '@mui/material/Tooltip';
import DeleteIcon from '@mui/icons-material/DeleteOutline';
import ListAltIcon from '@mui/icons-material/ListAlt';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import ErrorOutlineIcon from '@mui/icons-material/ErrorOutline';
import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutline';
import { formatCurrency } from '../../../utils/currency';
import AmountInput from '../../../components/AmountInput';
import CountUp from '../../../components/CountUp';
import FieldWarning from '../../../components/FieldWarning';
import RequiredMark from '../../../components/RequiredMark';
import Switch from '../../../components/Switch';
import HelpIcon from '../../../components/HelpIcon';
import SupplierAutocomplete from '../../../components/SupplierAutocomplete';
import BuyItems from '../shared/BuyItems';
import BalanceSummary, { balanceAfter } from '../../proveedor/shared/BalanceSummary';
import { BUY_BALANCE_HELP_TEXT, SIGN_HELP_TEXT, calculateBlockTotals, getExistingBuyWarning } from '../shared/buyBlockUtils';

const labelCls = 'block text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider mb-1.5';
const DETAIL_TITLE = 'Detalle de productos · el importe se calcula con estas líneas';

// Datos y acciones de una fila, compartidos por la versión de tabla (web) y la de tarjeta (mobile).
const useBulkRow = ({ entry, onChange, options, excludedSupplierIds }) => {
  const { block } = entry;
  const { suppliers } = options;
  const { subtotal, total } = calculateBlockTotals(block);
  const supplier = block.supplier;
  const supplierBalance = supplier && (suppliers.find((s) => s.id === supplier.id) || supplier).cuenta_corriente;

  const updateBlock = useCallback((changes) => onChange((prev) => ({ ...prev, ...changes })), [onChange]);
  const updateItems = useCallback((updater) => onChange((prev) => ({ ...prev, items: updater(prev.items) })), [onChange]);

  const availableSuppliers = suppliers.filter(
    (s) => s.id === supplier?.id || !excludedSupplierIds.includes(s.id)
  );

  return { block, supplier, subtotal, total, supplierBalance, updateBlock, updateItems, availableSuppliers };
};

// Cuenta corriente del proveedor: saldo actual → saldo después de la compra (le suma el total).
const BalanceChange = ({ current, change }) => (
  <span className="inline-flex items-center gap-2 whitespace-nowrap">
    <span className="text-on-surface-muted">{formatCurrency(parseFloat(current) || 0)}</span>
    <ArrowForwardIcon aria-hidden="true" sx={{ fontSize: 14 }} className="text-on-surface-muted" />
    <CountUp value={balanceAfter(current, change)} className="font-bold text-amber-700 dark:text-amber-400" />
  </span>
);

const ServerErrors = ({ messages }) => (
  <div className="flex items-start gap-2 p-3 rounded-lg border border-red-500/40 bg-red-500/10 text-sm text-on-surface">
    <ErrorOutlineIcon sx={{ fontSize: 20, color: '#ef4444' }} />
    <ul className="space-y-1">
      {messages.map((message, index) => <li key={index}>{message}</li>)}
    </ul>
  </div>
);

const SupplierField = ({ id, row, errors, existingBuyDate, withLabel }) => (
  <>
    {withLabel && <label htmlFor={id} className={labelCls}>Proveedor<RequiredMark /></label>}
    <SupplierAutocomplete
      id={id}
      suppliers={row.availableSuppliers}
      value={row.supplier || null}
      onChange={(supplier) => row.updateBlock({ supplier })}
      hasError={Boolean(errors.supplier)}
      required
    />
    {errors.supplier && <p className="mt-1 text-xs text-red-500">{errors.supplier}</p>}
    {existingBuyDate && <FieldWarning>{getExistingBuyWarning(existingBuyDate)} Podés guardarla igual.</FieldWarning>}
  </>
);

// Con el detalle, el importe se calcula con los productos y queda bloqueado.
const AmountField = ({ row, errors, name }) => (
  <>
    <AmountInput
      name={name}
      value={row.block.hasDetail ? (row.subtotal > 0 ? String(row.subtotal) : '') : row.block.amount}
      onChange={(raw) => row.updateBlock({ amount: raw })}
      hasError={Boolean(errors.amount)}
      disabled={row.block.hasDetail}
      required={!row.block.hasDetail}
    />
    {errors.amount && <p className="mt-1 text-xs text-red-500">{errors.amount}</p>}
  </>
);

const SignField = ({ row, name }) => (
  <AmountInput name={name} value={row.block.sign} onChange={(raw) => row.updateBlock({ sign: raw })} />
);

/**
 * BulkBuyRow — una compra de la carga masiva: proveedor, importe, seña, total y cuenta corriente
 * del proveedor antes → después. El detalle de productos es opcional, como en la carga simple:
 * con él el importe se calcula. En web es una fila de la tabla (el detalle se abre debajo) y en mobile
 * una tarjeta. Una compra ya guardada (de un intento anterior) se muestra en verde y no se edita.
 *
 * Props:
 *   entry               — { key, block, savedBuy, serverErrors } (ver CompraBulkForm)
 *   position            — número de la fila (1, 2, ...)
 *   layout              — 'row' (tabla, web) o 'card' (mobile)
 *   onChange            — (updater: prevBlock => nextBlock) => void
 *   onRemove            — quitar la fila; sin él no hay botón
 *   options             — { suppliers, products, saleTypes } (ver useBuyOptions)
 *   errors              — errores de validación del bloque (ver validateBlock)
 *   excludedSupplierIds — proveedores elegidos en otras filas
 *   existingBuyDate     — fecha en la que el proveedor ya tiene otra compra (aviso, no bloquea)
 */
const BulkBuyRow = ({
  entry, position, layout = 'row', onChange, onRemove, options,
  errors = {}, excludedSupplierIds = [], existingBuyDate = null,
}) => {
  const supplierInputId = useId();
  const row = useBulkRow({ entry, onChange, options, excludedSupplierIds });
  const { block, supplier, total, supplierBalance } = row;
  const { products, saleTypes } = options;
  const toggleDetail = () => row.updateBlock({ hasDetail: !block.hasDetail });
  const fieldName = (field) => `${field}_${entry.key}`;

  const items = block.hasDetail && (
    <BuyItems
      items={block.items}
      onChange={row.updateItems}
      products={products}
      saleTypes={saleTypes}
      errors={errors}
      idPrefix={`${supplierInputId}-`}
      title={layout === 'row' ? DETAIL_TITLE : null}
    />
  );

  // ── Compra ya guardada ─────────────────────────────────────────────
  if (entry.savedBuy) {
    const saved = (
      <>
        <CheckCircleOutlineIcon sx={{ fontSize: 20, color: '#22c55e' }} />
        <span className="font-semibold">{entry.savedBuy.proveedor.nombre}</span>
        <span className="text-sm text-on-surface-muted">Compra #{String(entry.savedBuy.id).padStart(8, '0')} guardada</span>
      </>
    );

    if (layout === 'row') {
      return (
        <tr className="bg-green-500/10">
          <td className="px-2 py-3 border-b border-border-subtle text-center text-sm font-bold text-on-surface-muted">{position}</td>
          <td colSpan={3} className="px-2 py-3 border-b border-border-subtle">
            <span className="flex items-center gap-2 text-on-surface">{saved}</span>
          </td>
          <td className="px-2 py-3 border-b border-border-subtle text-right font-bold text-on-surface whitespace-nowrap">
            {formatCurrency(entry.savedBuy.importe)}
          </td>
          <td colSpan={2} className="border-b border-border-subtle" />
        </tr>
      );
    }

    return (
      <div className="flex flex-col gap-1 p-3 rounded-xl border border-green-500/40 bg-green-500/10">
        <div className="flex flex-wrap items-center gap-2 text-on-surface">{saved}</div>
        <span className="font-bold text-on-surface pl-7">{formatCurrency(entry.savedBuy.importe)}</span>
      </div>
    );
  }

  // ── Fila de la tabla (web) ─────────────────────────────────────────
  if (layout === 'row') {
    const cell = 'px-2 py-2 align-top border-b border-border-subtle';
    const hasExtraRow = block.hasDetail || entry.serverErrors.length > 0;

    return (
      <>
        <tr data-testid="bulk-buy-row">
          <td className={`${cell} ${hasExtraRow ? 'border-b-0' : ''}`}>
            <span className="mt-2 flex h-6 w-6 items-center justify-center rounded-full bg-accent/15 text-xs font-bold text-accent">{position}</span>
          </td>
          <td className={`${cell} ${hasExtraRow ? 'border-b-0' : ''}`} data-tour="bulk-supplier" data-tour-complete={Boolean(supplier)}>
            <SupplierField id={supplierInputId} row={row} errors={errors} existingBuyDate={existingBuyDate} />
          </td>
          <td className={`${cell} ${hasExtraRow ? 'border-b-0' : ''}`} data-tour="bulk-amount" data-tour-complete={row.subtotal > 0}>
            <AmountField row={row} errors={errors} name={fieldName('importe')} />
          </td>
          <td className={`${cell} ${hasExtraRow ? 'border-b-0' : ''}`}>
            <SignField row={row} name={fieldName('senia')} />
          </td>
          <td className={`${cell} ${hasExtraRow ? 'border-b-0' : ''} text-right whitespace-nowrap`}>
            <span className="inline-block pt-2.5 font-bold text-on-surface">
              {supplier || total > 0 ? <CountUp value={total} /> : '—'}
            </span>
          </td>
          <td className={`${cell} ${hasExtraRow ? 'border-b-0' : ''} text-right text-sm`}>
            <span className="inline-block pt-2.5">
              {supplier ? <BalanceChange current={supplierBalance} change={total} /> : <span className="text-on-surface-muted">—</span>}
            </span>
          </td>
          <td className={`${cell} ${hasExtraRow ? 'border-b-0' : ''} whitespace-nowrap text-right`}>
            <Tooltip title={block.hasDetail ? 'Quitar el detalle de productos' : 'Cargar detalle de productos'} arrow>
              <IconButton
                size="small"
                onClick={toggleDetail}
                aria-label="Detalle de productos"
                aria-pressed={block.hasDetail}
                data-tour="bulk-detail"
                sx={{ mt: 0.5, color: block.hasDetail ? 'var(--color-accent)' : 'var(--color-on-surface-muted)' }}
              >
                <ListAltIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            {onRemove && (
              <Tooltip title="Quitar proveedor" arrow>
                <IconButton size="small" onClick={onRemove} aria-label="Quitar proveedor" sx={{ mt: 0.5, color: 'var(--color-on-surface-muted)' }}>
                  <DeleteIcon fontSize="small" />
                </IconButton>
              </Tooltip>
            )}
          </td>
        </tr>

        {hasExtraRow && (
          <tr>
            <td className="border-b border-border-subtle" />
            <td colSpan={6} className="px-2 pb-4 border-b border-border-subtle space-y-3">
              {entry.serverErrors.length > 0 && <ServerErrors messages={entry.serverErrors} />}
              {items}
            </td>
          </tr>
        )}
      </>
    );
  }

  // ── Tarjeta (mobile) ───────────────────────────────────────────────
  return (
    <div
      className={`rounded-xl border bg-surface-card p-3 space-y-3 ${entry.serverErrors.length > 0 ? 'border-red-500/50' : 'border-border-subtle'}`}
      data-testid="bulk-buy-card"
    >
      <div className="flex items-center gap-3">
        <span className="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-full bg-accent/15 text-sm font-bold text-accent">{position}</span>
        <span className={`min-w-0 flex-1 truncate ${supplier ? 'font-semibold text-on-surface' : 'text-sm text-on-surface-muted'}`}>
          {supplier ? supplier.nombre : 'Elegí un proveedor'}
        </span>
        {onRemove && (
          <IconButton size="small" onClick={onRemove} aria-label="Quitar proveedor" sx={{ color: 'var(--color-on-surface-muted)' }}>
            <DeleteIcon fontSize="small" />
          </IconButton>
        )}
      </div>

      {entry.serverErrors.length > 0 && <ServerErrors messages={entry.serverErrors} />}

      <div data-tour="bulk-supplier" data-tour-complete={Boolean(supplier)}>
        <SupplierField id={supplierInputId} row={row} errors={errors} existingBuyDate={existingBuyDate} withLabel />
      </div>

      <div className="grid grid-cols-2 gap-3" data-tour="bulk-amount" data-tour-complete={row.subtotal > 0}>
        <div>
          <label className={labelCls}>Importe{!block.hasDetail && <RequiredMark />}</label>
          <AmountField row={row} errors={errors} name={fieldName('importe')} />
        </div>
        <div>
          <span className="flex items-center gap-1.5 mb-1.5">
            <span className={labelCls.replace(' mb-1.5', '')}>Seña</span>
            <HelpIcon text={SIGN_HELP_TEXT} />
          </span>
          <SignField row={row} name={fieldName('senia')} />
        </div>
      </div>

      <div className="flex flex-col gap-1" data-tour="bulk-detail">
        <label className={labelCls}>¿Cargar detalle de productos?</label>
        <div className="flex items-center justify-between h-11 bg-surface-low/50 px-4 rounded-lg">
          <span className="text-sm font-medium text-on-surface-muted">{block.hasDetail ? 'Sí' : 'No'}</span>
          <Switch checked={block.hasDetail} ariaLabel="¿Cargar detalle de productos?" onChange={toggleDetail} />
        </div>
        <p className="text-xs text-on-surface-muted">Opcional. Si lo activás, el importe se calcula con los productos.</p>
      </div>

      {items}

      {/* Igual que en la carga simple: total de la compra y cuenta corriente antes → después. */}
      {supplier && (
        <BalanceSummary
          totalLabel="Total de la compra"
          total={total}
          current={supplierBalance}
          change={total}
          helpText={BUY_BALANCE_HELP_TEXT}
        />
      )}
    </div>
  );
};

export default BulkBuyRow;
