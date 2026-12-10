import React from 'react';
import Tooltip from '@mui/material/Tooltip';
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';

// Label de un dato de los detalles: chico, en mayúsculas y gris.
export const detailLabelCls = 'block text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider mb-1.5';

// Clases literales para que Tailwind las genere (no arma clases con variables).
const COLUMNS = {
  1: 'md:grid-cols-1',
  2: 'md:grid-cols-2',
  3: 'md:grid-cols-3',
  4: 'md:grid-cols-4',
};

/**
 * DetailSection — sección de una pantalla de detalle: ícono y título arriba, y los datos en una tarjeta
 * con una grilla (una columna en mobile).
 *
 * Props:
 *   icon    — ícono de MUI del título
 *   title   — título de la sección
 *   tooltip — opcional: explicación en el ícono de información al lado del título
 *   cols    — columnas de la grilla en desktop (1 a 4, default 3)
 *   danger  — ícono y borde en rojo (ej. la sección de la anulación)
 */
export default function DetailSection({ icon, title, tooltip, cols = 3, danger = false, children }) {
  return (
    <section className="space-y-3">
      <div className="flex items-center gap-2 px-1">
        <span className={danger ? 'text-red-500' : 'text-blue-lahuerta'}>{icon}</span>
        <h2 className="text-base font-semibold text-on-surface">{title}</h2>
        {tooltip && (
          <Tooltip title={tooltip} placement="top" arrow>
            <InfoOutlinedIcon aria-label={tooltip} sx={{ fontSize: 16, color: '#9ca3af', cursor: 'help' }} />
          </Tooltip>
        )}
      </div>
      <div
        className={`bg-surface-card p-6 rounded-xl shadow-sm border ${danger ? 'border-red-500/40' : 'border-border-subtle'} grid grid-cols-1 ${COLUMNS[cols] || COLUMNS[3]} gap-6`}
      >
        {children}
      </div>
    </section>
  );
}

/**
 * DetailField — un dato de un detalle: label arriba y valor abajo ('—' si está vacío).
 */
export function DetailField({ label, value }) {
  return (
    <div className="flex flex-col gap-1">
      <span className={detailLabelCls}>{label}</span>
      <span className="text-sm text-on-surface">{value || '—'}</span>
    </div>
  );
}
