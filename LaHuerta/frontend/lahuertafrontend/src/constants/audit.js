// Auditoría de operaciones (DEV-156): secciones y tipos de cambio, iguales que en el backend
// (auditoria/constants.py). Solo la consulta el socio.

// Secciones auditadas: la clave es la de la API (/api/audit/<clave>/<id>/) y detailPath la pantalla
// de detalle del registro en el frontend. recordPrefix: en mobile, donde no está la columna Sección, se
// antepone al nombre de los registros que no dicen qué son (un cliente o un proveedor van por su nombre).
export const AUDIT_SECTIONS = [
  { value: 'client-payment', name: 'Pagos de clientes', detailPath: '/client-payment/detail' },
  { value: 'purchase-payment', name: 'Pagos de compras', detailPath: '/purchase-payment/detail' },
  { value: 'checks', name: 'Cheques', detailPath: '/check/detail' },
  { value: 'own-checks', name: 'Cheques propios', detailPath: '/own-check/detail' },
  { value: 'bill', name: 'Facturas', detailPath: '/bill/detail' },
  { value: 'buy', name: 'Compras', detailPath: '/buy/detail' },
  { value: 'expense', name: 'Gastos', detailPath: '/expense/detail' },
  { value: 'empty-movement', name: 'Movimientos de vacíos', detailPath: '/empty-movement/detail' },
  { value: 'client', name: 'Clientes', detailPath: '/client/detail', recordPrefix: 'Cliente' },
  { value: 'supplier', name: 'Proveedores', detailPath: '/supplier/detail', recordPrefix: 'Proveedor' },
];

// Tipos de cambio, con el tono de su etiqueta (StatusBadge): alta en verde, modificación en ámbar,
// anulación y baja en rojo.
export const AUDIT_CHANGE_TYPES = [
  { value: 'created', name: 'Alta', tone: 'success' },
  { value: 'updated', name: 'Modificación', tone: 'warning' },
  { value: 'cancelled', name: 'Anulación', tone: 'danger' },
  { value: 'deleted', name: 'Baja', tone: 'danger' },
];

export const auditChangeTone = (type) => AUDIT_CHANGE_TYPES.find((t) => t.value === type)?.tone || 'warning';

export const auditRecordDetailPath = (entity, recordId) => {
  const section = AUDIT_SECTIONS.find((s) => s.value === entity);
  return section ? `${section.detailPath}/${recordId}` : null;
};

// Id de una fila del listado: la ruta de su detalle (/audit/detail/<entidad>/<registro>/<cambio>).
export const auditRowId = (change) => `${change.entity}/${change.record_id}/${change.change_id}`;

// Nombre del registro en mobile: con la sección delante si el nombre no la dice (ej. "Cliente · Don Tito").
export const auditMobileRecordName = (entity, recordLabel) => {
  const prefix = AUDIT_SECTIONS.find((s) => s.value === entity)?.recordPrefix;
  return prefix ? `${prefix} · ${recordLabel}` : recordLabel;
};
