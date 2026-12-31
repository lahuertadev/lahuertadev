import React from 'react';
import { RoleSelect, StatusSelect } from '../../../pages/usuario/shared/UserSelects';
import { formatDateTime, formatRelativeTime } from '../../../utils/date';

const centered = { display: 'flex', alignItems: 'center', justifyContent: 'center', width: '100%', height: '100%' };

const RoleCell = ({ params, onChangeRole, busyId }) => (
  <div style={centered}>
    <RoleSelect role={params.value} busy={busyId === params.row.id} onChange={(role) => onChangeRole(params.row.id, role)} />
  </div>
);

// Un Socio no puede cambiarse el estado a sí mismo ni a otro Socio: se muestra fijo.
const StatusCell = ({ params, onChangeStatus, currentUserId, busyId }) => (
  <div style={centered}>
    <StatusSelect
      isActive={Boolean(params.value)}
      isPending={params.row.pendingApproval}
      busy={busyId === params.row.id}
      readOnly={params.row.id === currentUserId || params.row.role === 'superuser'}
      onChange={(isActive) => onChangeStatus(params.row.id, isActive)}
    />
  </div>
);

/**
 * Columnas de la grilla de Usuarios.
 * Requiere handlers para las acciones por fila (togglear estado, cambiar rol),
 * porque a diferencia del resto de las grillas del proyecto estas columnas
 * disparan un PATCH en vez de navegar a otra pantalla.
 *
 * @param {(id: number, isActive: boolean) => void} onChangeStatus
 * @param {(id: number, role: string) => void} onChangeRole
 * @param {number} currentUserId — id del usuario logueado, para ocultar su propia acción de estado
 * @param {number|null} busyId — id de la fila con una acción en curso (deshabilita botones)
 */
export const getColumns = ({ onChangeStatus, onChangeRole, currentUserId, busyId }) => [
  { field: 'name', headerName: 'Nombre', align: 'center', headerAlign: 'center', flex: 1 },
  { field: 'email', headerName: 'Email', align: 'center', headerAlign: 'center', flex: 1, hiddenOnMobile: true },
  {
    field: 'role',
    headerName: 'Rol',
    minWidth: 170,
    align: 'center',
    headerAlign: 'center',
    hiddenOnMobile: true,
    renderCell: (params) => <RoleCell params={params} onChangeRole={onChangeRole} busyId={busyId} />,
  },
  {
    field: 'active',
    headerName: 'Estado',
    minWidth: 150,
    align: 'center',
    headerAlign: 'center',
    renderCell: (params) => (
      <StatusCell params={params} onChangeStatus={onChangeStatus} currentUserId={currentUserId} busyId={busyId} />
    ),
  },
  { field: 'createdAt', headerName: 'Fecha de alta', align: 'center', headerAlign: 'center', hiddenOnMobile: true },
  {
    // El valor es el instante del último login (ISO), así ordena por fecha; la celda lo muestra como
    // "hace X horas" y el tooltip con la fecha y hora exacta.
    field: 'lastLogin',
    headerName: 'Última conexión',
    mobileHeaderName: 'Conexión',
    width: 170,
    align: 'center',
    headerAlign: 'center',
    valueFormatter: (value) => formatRelativeTime(value) || 'Nunca',
    tooltip: (row) => formatDateTime(row.lastLogin),
  },
];
