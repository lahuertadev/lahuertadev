import React from 'react';
import StatusBadge from '../../../components/StatusBadge';
import { auditChangeTone } from '../../audit';

// En mobile, Fecha, Usuario, Sección y Registro van juntas en la columna Cambio: el registro y, abajo,
// quién y cuándo (fecha corta). Así entran Cambio y Tipo.
export const columns = [
  {
    field: 'mobileSummary',
    headerName: 'Cambio',
    mobileOnly: true,
    mobileFlex: 3,
    align: 'left',
    headerAlign: 'left',
    renderCell: (params) => (
      <div className="flex h-full min-w-0 flex-col justify-center leading-tight">
        <span className="truncate text-sm font-semibold text-on-surface">{params.row.mobileRecord}</span>
        <span className="truncate text-xs text-on-surface-muted">{params.row.user} · {params.row.shortDate}</span>
      </div>
    ),
  },
  { field: 'date', headerName: 'Fecha', flex: 1, align: 'center', headerAlign: 'center', hiddenOnMobile: true },
  { field: 'user', headerName: 'Usuario', flex: 1, align: 'center', headerAlign: 'center', hiddenOnMobile: true },
  { field: 'section', headerName: 'Sección', flex: 1, align: 'center', headerAlign: 'center', hiddenOnMobile: true },
  { field: 'record', headerName: 'Registro', flex: 2, align: 'center', headerAlign: 'center', hiddenOnMobile: true },
  {
    field: 'typeLabel',
    headerName: 'Tipo',
    flex: 1,
    mobileFlex: 2,
    align: 'center',
    headerAlign: 'center',
    renderCell: (params) => (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
        <StatusBadge tone={auditChangeTone(params.row.type)} label={params.value} />
      </div>
    ),
  },
];
