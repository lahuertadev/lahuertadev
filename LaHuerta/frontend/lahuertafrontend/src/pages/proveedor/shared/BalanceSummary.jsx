import React from 'react';
import Tooltip from '@mui/material/Tooltip';
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import { formatCurrency } from '../../../utils/currency';

const BALANCE_HELP_TEXT = 'Lo que La Huerta le debe al proveedor hoy y cómo queda al confirmar. Si mientras tanto se carga otra operación del proveedor, se calcula sobre el saldo que tenga en ese momento.';

const labelCls = 'text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider';

// Saldo que queda al sumarle el cambio (positivo sube lo que se le debe, negativo lo baja).
export const balanceAfter = (current, change) => (parseFloat(current) || 0) + (parseFloat(change) || 0);

/**
 * BalanceSummary — franja de resumen de una operación con el proveedor: a un lado el total y al otro
 * la cuenta corriente antes → después de confirmar. En mobile las dos mitades se apilan.
 * Es una previsualización: el movimiento se registra al guardar.
 *
 * Props:
 *   totalLabel — label del total (ej. 'Total de la compra')
 *   total      — importe de la operación
 *   current    — cuenta_corriente del proveedor
 *   change     — cuánto la mueve la operación (positivo sube, negativo baja)
 *   className  — clases extra del contenedor
 */
export default function BalanceSummary({ totalLabel = 'Total', total, current, change, className = '' }) {
  return (
    <div
      className={`flex flex-col md:flex-row rounded-lg border border-border-subtle bg-surface-low/50 divide-y md:divide-y-0 md:divide-x divide-border-subtle ${className}`}
      data-testid="balance-summary"
    >
      <div className="flex-1 flex flex-col gap-1 px-4 py-3 md:px-5">
        <span className={labelCls}>{totalLabel}</span>
        <span className="text-xl font-bold text-on-surface" data-testid="balance-summary-total">
          {formatCurrency(parseFloat(total) || 0)}
        </span>
      </div>

      <div className="flex-1 flex flex-col gap-1 px-4 py-3 md:px-5">
        <span className="flex items-center gap-1.5">
          <span className={labelCls}>Cuenta corriente del proveedor</span>
          <Tooltip title={BALANCE_HELP_TEXT} placement="top" arrow>
            <InfoOutlinedIcon aria-label={BALANCE_HELP_TEXT} sx={{ fontSize: 14, color: '#9ca3af', cursor: 'help', '&:hover': { color: '#4a7bc4' } }} />
          </Tooltip>
        </span>
        <span className="flex items-center gap-2 text-lg whitespace-nowrap">
          <span className="text-on-surface-muted" data-testid="balance-summary-current">
            {formatCurrency(parseFloat(current) || 0)}
          </span>
          <ArrowForwardIcon aria-hidden="true" sx={{ fontSize: 16 }} className="text-on-surface-muted" />
          <span className="font-bold text-amber-700 dark:text-amber-400" data-testid="balance-summary-after">
            {formatCurrency(balanceAfter(current, change))}
          </span>
        </span>
      </div>
    </div>
  );
}
