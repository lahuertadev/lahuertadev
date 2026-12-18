import { useEffect, useState } from 'react';
import axios from 'axios';
import { auditUrl, authUsersUrl } from '../../../constants/urls';
import { columns } from '../../../constants/grid/Auditoria';
import { AUDIT_CHANGE_TYPES, AUDIT_SECTIONS, auditMobileRecordName, auditRowId } from '../../../constants/audit';
import { formatDateTime } from '../../../utils/date';
import GenericList from '../../../components/List';

// Fecha corta para mobile: dd/mm hh:mm (el año se ve en el detalle).
const shortDateTime = (dateTime) => (dateTime ? `${dateTime.slice(0, 5)} ${dateTime.slice(11)}` : '');

export const mapAuditData = (data) => data.map((change) => {
  const date = formatDateTime(change.date);
  return {
    id: auditRowId(change),
    date,
    shortDate: shortDateTime(date),
    user: change.user || 'Sin usuario',
    section: change.entity_label,
    record: change.record_label,
    mobileRecord: auditMobileRecordName(change.entity, change.record_label),
    type: change.type,
    typeLabel: change.type_label,
  };
});

export const userOptions = (users) => users.map((user) => ({
  name: `${user.first_name || ''} ${user.last_name || ''}`.trim() || user.username,
  value: user.id,
}));

const buildData = (users) => ({
  title: 'Auditoría',
  subtitle: 'Quién cargó, modificó, anuló o borró cada registro, y cuándo. Se muestran los últimos 500 cambios: usá los filtros para acotar.',
  fetchUrl: { baseUrl: auditUrl, detailUrl: '/audit/detail' },
  columns,
  mapData: mapAuditData,
  filtersConfig: [
    { label: 'Fecha desde', name: 'fecha_desde', type: 'date' },
    { label: 'Fecha hasta', name: 'fecha_hasta', type: 'date' },
    { label: 'Usuario', name: 'usuario', type: 'select', options: users },
    { label: 'Sección', name: 'seccion', type: 'select', options: AUDIT_SECTIONS },
    { label: 'Tipo', name: 'tipo', type: 'select', options: AUDIT_CHANGE_TYPES },
  ],
  showAdd: false,
  showEdit: false,
  showDelete: false,
  multiSelect: false,
});

const AuditList = () => {
  const [data, setData] = useState(buildData([]));

  useEffect(() => {
    axios.get(authUsersUrl).then((res) => {
      const list = Array.isArray(res.data) ? res.data : res.data?.results || [];
      setData(buildData(userOptions(list)));
    }).catch(() => {});
  }, []);

  return <GenericList data={data} />;
};

export default AuditList;
