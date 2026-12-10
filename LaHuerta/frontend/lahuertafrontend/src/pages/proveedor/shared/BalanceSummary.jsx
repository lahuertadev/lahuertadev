import React from 'react';
import Tooltip from '@mui/material/Tooltip';
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import CountUp from '../../../components/CountUp';

const DEFAULT_HELP_TEXT = 'A la izquierda, el saldo actual: lo que La Huerta le debe hoy al proveedor. A la derecha, el saldo con el que queda después de esta operación.';

const labelCls = 'text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider';

// Saldo que queda al sumarle el cambio (positivo sube lo que se le debe, negativo lo baja).
export const balanceAfter = (current, change) => (parseFloat(current) || 0) + (parseFloat(change) || 0);

/**
 * BalanceSummary — franja de resumen de una operación con el proveedor: a un lado el total y al otro
 * la cuenta corriente antes → después de confirmar. En mobile las dos mitades se apilan.
 * Los importes se animan al cambiar (CountUp), igual que el total de la facturación.
 * Es una previsualización: el movimiento se registra al guardar.
 *
 * Props:
 *   totalLabel — label del total (ej. 'Total de la compra')
 *   total      — importe de la operación
 *   current    — cuenta_corriente del proveedor
 *   change     — cuánto la mueve la operación (positivo sube, negativo baja)
 *   helpText   — explicación del saldo actual y el posterior, en el tooltip de la cuenta corriente
 *   className  — clases extra del contenedor
 */
export default function BalanceSummary({ totalLabel = 'Total', total, current, change, helpText = DEFAULT_HELP_TEXT, className = '' }) {
  return (
    <div
      className={`flex flex-col md:flex-row rounded-lg border border-border-subtle bg-surface-low/50 divide-y md:divide-y-0 md:divide-x divide-border-subtle ${className}`}
      data-testid="balance-summary"
    >
      <div className="flex-1 flex flex-col gap-1 px-4 py-3 md:px-5">
        <span className={labelCls}>{totalLabel}</span>
        <span className="text-xl font-bold text-on-surface" data-testid="balance-summary-total">
          <CountUp value={parseFloat(total) || 0} />
        </span>
      </div>

      <div className="flex-1 flex flex-col gap-1 px-4 py-3 md:px-5">
        <span className="flex items-center gap-1.5">
          <span className={labelCls}>Cuenta corriente del proveedor</span>
          <Tooltip title={helpText} placement="top" arrow>
            <InfoOutlinedIcon aria-label={helpText} sx={{ fontSize: 14, color: '#9ca3af', cursor: 'help', '&:hover': { color: '#4a7bc4' } }} />
          </Tooltip>
        </span>
        <span className="flex items-center gap-2 text-lg whitespace-nowrap">
          <span className="text-on-surface-muted" data-testid="balance-summary-current">
            <CountUp value={parseFloat(current) || 0} />
          </span>
          <ArrowForwardIcon aria-hidden="true" sx={{ fontSize: 16 }} className="text-on-surface-muted" />
          <span className="font-bold text-amber-700 dark:text-amber-400" data-testid="balance-summary-after">
            <CountUp value={balanceAfter(current, change)} />
          </span>
        </span>
      </div>
    </div>
  );
}
