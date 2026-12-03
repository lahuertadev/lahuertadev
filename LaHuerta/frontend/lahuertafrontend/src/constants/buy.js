// Estado de una compra (DEV-159), mismos valores que BuyState de compra/constants.py.
// Una compra no se elimina: se anula, con un motivo, y queda como registro.
export const BUY_STATES = {
  CURRENT: 'VIGENTE',
  CANCELLED: 'ANULADA',
};

export const isCancelledBuy = (buy) => buy?.estado_compra === BUY_STATES.CANCELLED;

// Solapas del listado (parámetro payment_status del backend). Vigentes al entrar; Por pagar junta
// las pendientes y las parciales (las que tienen saldo); Anuladas, en rojo, trae solo las anuladas.
export const BUY_LIST_TABS = {
  param: 'payment_status',
  ariaLabel: 'Estado de las compras',
  options: [
    { label: 'Vigentes', value: '' },
    { label: 'Por pagar', value: 'por_pagar', tone: 'attention' },
    { label: 'Abonadas', value: 'abonadas' },
    { label: 'Anuladas', value: 'anuladas', tone: 'danger' },
  ],
};

// Motivo obligatorio al anular una compra (ReasonField).
export const CANCEL_BUY_REASON = {
  label: 'Motivo de la anulación',
  placeholder: 'Ej.: se cargó dos veces, la operación se cayó…',
};
