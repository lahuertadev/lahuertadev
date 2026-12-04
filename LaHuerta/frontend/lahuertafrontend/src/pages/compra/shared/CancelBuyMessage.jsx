import React from 'react';
import AccountBalanceWalletOutlinedIcon from '@mui/icons-material/AccountBalanceWalletOutlined';
import PaymentsOutlinedIcon from '@mui/icons-material/PaymentsOutlined';
import DeleteMessage from '../../../components/DeleteMessage';
import { formatCurrency } from '../../../utils/currency';
import { formatBuyNumber } from '../../../constants/purchasePaymentTypes';

const iconSx = { fontSize: 16 };

// Lo que la compra le sumó a la cuenta corriente del proveedor: el importe menos la seña.
const netDebt = (buy) => parseFloat(buy.importe || 0) - parseFloat(buy.senia || 0);

// Qué pasa al anular una compra (DEV-159). Lo usan el listado y el detalle.
// buy: { id, importe, senia, proveedor: { nombre }, current_payments: [{ id, importe_aplicado }] }.
export const cancelBuyEffects = (buy) => [
  { icon: <AccountBalanceWalletOutlinedIcon sx={iconSx} />, text: `La deuda con el proveedor baja ${formatCurrency(netDebt(buy))}.` },
  ...(buy.current_payments || []).map((payment) => ({
    icon: <PaymentsOutlinedIcon sx={iconSx} />,
    text: `El pago N° ${formatBuyNumber(payment.id)} deja de aplicarle ${formatCurrency(payment.importe_aplicado)}: `
      + 'esa plata queda a cuenta, a tu favor con el proveedor.',
  })),
];

const CancelBuyMessage = ({ buy }) => (
  <DeleteMessage
    summary={(
      <>
        Vas a anular la compra N° <strong>{formatBuyNumber(buy.id)}</strong> de <strong>{buy.proveedor?.nombre || '—'}</strong> por{' '}
        <strong>{formatCurrency(buy.importe)}</strong>
        {/* La seña explica por qué la deuda baja menos que el importe. */}
        {parseFloat(buy.senia) > 0 && <> (con <strong>{formatCurrency(buy.senia)}</strong> de seña)</>}. Queda como registro y
        no se puede editar.
      </>
    )}
    effects={cancelBuyEffects(buy)}
  />
);

export default CancelBuyMessage;
