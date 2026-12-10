import React from 'react';
import AccountBalanceWalletIcon from '@mui/icons-material/AccountBalanceWalletOutlined';
import DetailSection, { DetailField, detailLabelCls } from '../../../components/DetailSection';
import { formatCurrency } from '../../../utils/currency';
import { formatDate } from '../../../utils/date';

const HELP_TEXT = 'Cómo movió la operación la cuenta corriente del proveedor: un importe positivo sube lo que se le debe y uno negativo lo baja.';

// Importe con signo: "+$400.000,00" sube la cuenta, "-$400.000,00" la baja.
export const formatSignedAmount = (amount) => {
  const value = parseFloat(amount);
  return value > 0 ? `+${formatCurrency(value)}` : formatCurrency(value);
};

/**
 * AccountMovements — movimientos de la cuenta corriente del proveedor que generó una operación
 * (compra o pago), con el saldo antes y después de cada uno. Sin movimientos (operaciones cargadas
 * antes de que se registraran) no se muestra.
 *
 * Props:
 *   movements — account_movements del detalle: [{ id, fecha, descripcion, importe, saldo_anterior, saldo_posterior, numero_cheque }]
 */
export default function AccountMovements({ movements }) {
  if (!movements?.length) return null;

  return (
    <DetailSection
      icon={<AccountBalanceWalletIcon sx={{ fontSize: 20 }} />}
      title="Cuenta corriente del proveedor"
      tooltip={HELP_TEXT}
      cols={1}
    >
      {movements.map((movement) => (
        <div key={movement.id} className="grid grid-cols-2 md:grid-cols-4 gap-6 pb-6 border-b border-border-subtle last:border-b-0 last:pb-0">
          <div className="col-span-2 md:col-span-1 flex flex-col gap-1">
            <span className={detailLabelCls}>Movimiento</span>
            <span className="text-sm font-medium text-on-surface">{movement.descripcion}</span>
            <span className="text-xs text-on-surface-muted">
              {formatDate(movement.fecha)}
              {movement.numero_cheque && ` · Cheque N° ${movement.numero_cheque}`}
            </span>
          </div>
          <div className="col-span-2 md:col-span-1 flex flex-col gap-1">
            <span className={detailLabelCls}>Importe</span>
            <span className="text-sm font-semibold text-on-surface whitespace-nowrap">{formatSignedAmount(movement.importe)}</span>
          </div>
          <DetailField label="Saldo anterior" value={formatCurrency(movement.saldo_anterior)} />
          <DetailField label="Saldo posterior" value={formatCurrency(movement.saldo_posterior)} />
        </div>
      ))}
    </DetailSection>
  );
}
