import React from 'react';
import ReadonlyField from '../../../components/ReadonlyField';
import { formatCurrency } from '../../../utils/currency';
import { balanceAfter } from './BalanceSummary';

export { balanceAfter };

const CURRENT_HELP_TEXT = 'Lo que La Huerta le debe hoy al proveedor, incluido su saldo inicial.';
const AFTER_HELP_TEXT = 'Cómo queda la cuenta corriente del proveedor al confirmar. Si mientras tanto se carga otra operación del proveedor, se calcula sobre el saldo que tenga en ese momento.';

/**
 * BalancePreview — saldo actual de la cuenta corriente del proveedor y el que va a quedar al confirmar
 * el formulario (compra o pago). Es una previsualización: el movimiento se registra al guardar.
 *
 * Props:
 *   current    — cuenta_corriente del proveedor
 *   change     — cuánto la mueve la operación (positivo sube, negativo baja)
 *   afterLabel — label del saldo después (ej. 'Saldo después del pago')
 *   className  — clases extra del contenedor
 */
export default function BalancePreview({ current, change, afterLabel = 'Saldo después', className = '' }) {
  return (
    <div className={`grid grid-cols-2 gap-4 ${className}`}>
      <ReadonlyField label="Saldo actual" value={formatCurrency(parseFloat(current) || 0)} helpText={CURRENT_HELP_TEXT} />
      <ReadonlyField label={afterLabel} value={formatCurrency(balanceAfter(current, change))} highlight helpText={AFTER_HELP_TEXT} />
    </div>
  );
}
