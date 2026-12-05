import React from 'react';

// Sin opción elegida, el texto (el placeholder) va en gris, como el placeholder de un input.
const selectCls = (hasError, isLocked, isEmpty) =>
  isLocked
    ? 'w-full bg-field-locked px-3 py-2.5 rounded-lg border border-field-locked-border text-sm text-on-surface-muted cursor-not-allowed'
    : `w-full bg-surface-low px-3 py-2.5 rounded-lg border text-sm ${isEmpty ? 'text-on-surface-muted' : 'text-on-surface'} focus:outline-none focus:ring-2 transition-all ${
        hasError
          ? 'border-red-400 ring-2 ring-red-100'
          : 'border-border-subtle focus:border-blue-lahuerta/40 focus:ring-blue-lahuerta/10'
      }`;

const labelCls = 'block text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider mb-1.5';

/**
 * BasicSelect — select nativo estilizado con los tokens del proyecto.
 *
 * Props:
 *   label      — texto del label (renderizado arriba)
 *   name       — name del campo
 *   value      — opción seleccionada como objeto { name, value } o ''
 *   options    — array de { name, value }
 *   onChange   — callback con { target: { name, value: opciónCompleta } }
 *   helperText — mensaje de error/ayuda
 *   error      — alias para helperText
 *   disabled   — campo bloqueado (no editable): se ve grisado y con cursor "no permitido",
 *                acorde al tema claro/oscuro
 *   placeholder — texto de la opción vacía (default: 'Seleccionar...'). Usar uno más corto
 *                 en selects angostos (ej. dentro de una columna de tabla) para que no se corte: en ese caso
                 usar 'Elegir' y darle a la columna al menos w-36 (ej. Tipo venta en compras).
 */
export default function BasicSelect({ label, name, value, options = [], onChange, helperText, error, disabled = false, placeholder = 'Seleccionar...' }) {
  const isError = Boolean(error) || Boolean(helperText);

  const handleChange = (e) => {
    const rawValue = e.target.value;
    const selected = options.find((opt) => String(opt.value) === rawValue) ?? null;
    onChange({ target: { name, value: selected } });
  };

  return (
    <div className="w-full">
      {label && <label className={labelCls}>{label}</label>}
      <select
        id={name}
        name={name}
        value={value?.value ?? ''}
        onChange={handleChange}
        disabled={disabled}
        className={selectCls(isError, disabled, !value?.value && value?.value !== 0)}
      >
        <option value="">{placeholder}</option>
        {options.map((opt) => (
          <option key={opt.value} value={opt.value} className="text-on-surface">
            {opt.name}
          </option>
        ))}
      </select>
      {(helperText || error) && (
        <p className="mt-1 text-xs text-red-500">{error || helperText}</p>
      )}
    </div>
  );
}
