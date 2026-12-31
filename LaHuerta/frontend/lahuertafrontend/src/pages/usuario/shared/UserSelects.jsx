import React from 'react';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import { ROLE_CONFIG } from '../../../constants/roles';
import { BADGE_COLORS } from '../../../constants/badgeColors';

// Rol y Estado de un usuario como pill de color con un <select> nativo invisible encima: conserva el popup
// del navegador (igual que "Cliente" en FacturaForm.js) pero se ve como un badge con flecha. Los usan la
// grilla de Usuarios (desktop y Estado en mobile) y el detalle del usuario en mobile.

const ROLE_MENU_OPTIONS = [
  { value: 'administrator', label: 'Administrador' },
  { value: 'employee', label: 'Empleado' },
];

// "Pendiente" no es una opción elegible: es solo el rótulo de un usuario que todavía no fue revisado
// (approved_at=None). El select ofrece los dos estados a los que el Socio puede moverlo; cualquiera de los
// dos lo saca de "pendiente" para siempre (ver UserRepository.set_active_status).
const STATUS_MENU_OPTIONS = [
  { value: 'true', label: 'Activo' },
  { value: 'false', label: 'Inactivo' },
];

const STATUS_CONFIG = {
  active: { label: 'Activo', ...BADGE_COLORS.green },
  inactive: { label: 'Inactivo', ...BADGE_COLORS.red },
  pending: { label: 'Pendiente', ...BADGE_COLORS.yellow },
};

const pillStyle = (bg, color) => ({
  display: 'inline-flex',
  alignItems: 'center',
  gap: '2px',
  padding: '4px 10px',
  borderRadius: '999px',
  fontSize: '0.75rem',
  fontWeight: 600,
  lineHeight: '16px',
  backgroundColor: bg,
  color,
  whiteSpace: 'nowrap',
});

const hiddenSelectStyle = (busy) => ({
  position: 'absolute',
  inset: 0,
  width: '100%',
  height: '100%',
  opacity: 0,
  border: 'none',
  cursor: busy ? 'default' : 'pointer',
});

const PillSelect = ({ cfg, value, options, onChange, busy, ariaLabel }) => (
  // stopPropagation: en mobile el toque en la fila de la grilla abre el detalle; el del select no.
  <div
    style={{ position: 'relative', display: 'inline-flex', opacity: busy ? 0.6 : 1 }}
    onClick={(e) => e.stopPropagation()}
  >
    <span style={{ ...pillStyle(cfg.bg, cfg.color), pointerEvents: 'none' }}>
      {cfg.label}
      <ExpandMoreIcon sx={{ fontSize: 14 }} />
    </span>
    <select
      aria-label={ariaLabel}
      value={value}
      disabled={busy}
      onChange={(e) => onChange(e.target.value)}
      style={hiddenSelectStyle(busy)}
    >
      {options.map((opt) => (
        <option key={opt.value} value={opt.value}>{opt.label}</option>
      ))}
    </select>
  </div>
);

/**
 * Rol del usuario. El de un Socio no se cambia desde la app: se muestra fijo.
 *
 * @param {string} role
 * @param {(role: string) => void} onChange
 * @param {boolean} busy — hay un cambio en curso
 * @param {boolean} readOnly — se muestra el rol sin select
 */
export const RoleSelect = ({ role, onChange, busy = false, readOnly = false }) => {
  const cfg = ROLE_CONFIG[role] || { label: role, ...BADGE_COLORS.gray };
  if (readOnly || role === 'superuser') return <span style={pillStyle(cfg.bg, cfg.color)}>{cfg.label}</span>;
  return <PillSelect cfg={cfg} value={role} options={ROLE_MENU_OPTIONS} onChange={onChange} busy={busy} ariaLabel="Rol" />;
};

/**
 * Estado del usuario: Activo, Inactivo o Pendiente (nunca revisado).
 *
 * @param {boolean} isActive
 * @param {boolean} isPending — todavía nadie decidió su estado
 * @param {(isActive: boolean) => void} onChange
 * @param {boolean} busy — hay un cambio en curso
 * @param {boolean} readOnly — se muestra el estado sin select (el propio Socio u otro Socio)
 */
export const StatusSelect = ({ isActive, isPending, onChange, busy = false, readOnly = false }) => {
  const cfg = STATUS_CONFIG[isActive ? 'active' : isPending ? 'pending' : 'inactive'];
  if (readOnly) return <span style={pillStyle(cfg.bg, cfg.color)}>{cfg.label}</span>;
  return (
    <PillSelect
      cfg={cfg}
      value={String(Boolean(isActive))}
      options={STATUS_MENU_OPTIONS}
      onChange={(value) => onChange(value === 'true')}
      busy={busy}
      ariaLabel="Estado"
    />
  );
};
