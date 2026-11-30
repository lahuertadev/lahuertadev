import React, { useRef } from 'react';
import useSpotlight from '../../hooks/useSpotlight';

const VARIANTS = {
  // Acción secundaria con color de acento (ej. Volver).
  outline: {
    className: 'border border-border-subtle bg-surface-card text-accent hover:border-accent/50 hover:shadow-md',
    glow: 'rgb(var(--color-accent-rgb) / 0.22)',
  },
  // Salir sin guardar: neutro, se tiñe de rojo al pasar el cursor.
  cancel: {
    className: 'border border-border-subtle bg-surface-card text-on-surface-muted hover:border-red-400 hover:text-red-500 hover:shadow-md',
    glow: 'rgb(239 68 68 / 0.18)',
  },
  // Salir de un diálogo de confirmación: neutro, sin teñirse (la acción segura no se marca en rojo).
  neutral: {
    className: 'border border-border-subtle bg-surface-card text-on-surface-muted hover:border-on-surface-muted/40 hover:text-on-surface hover:shadow-md',
    glow: 'rgb(var(--color-on-surface-muted-rgb) / 0.16)',
  },
  // Acción destructiva (ej. Eliminar seleccionados): rojo translúcido para que se lea en ambos temas.
  danger: {
    className: 'border border-red-500/30 bg-red-500/10 text-red-500 hover:border-red-500/60 hover:shadow-md',
    glow: 'rgb(239 68 68 / 0.22)',
  },
  // Confirmar a pesar de una advertencia (ej. guardar una compra con avisos): ámbar translúcido.
  warning: {
    className: 'border border-amber-500/40 bg-amber-500/10 text-amber-700 dark:text-amber-400 hover:border-amber-500/70 hover:shadow-md',
    glow: 'rgb(245 158 11 / 0.22)',
  },
  // Acción principal de un detalle (ej. Editar): azul translúcido, como danger pero en azul. Se distingue
  // sin ser un botón relleno, que queda para confirmar en formularios y diálogos.
  soft: {
    className: 'border border-accent/35 bg-accent/10 text-accent hover:border-accent/65 hover:shadow-md',
    glow: 'rgb(var(--color-accent-rgb) / 0.25)',
  },
  // Acción principal (ej. Confirmar). Azul fijo para que el texto blanco se lea en ambos temas.
  primary: {
    className: 'border border-blue-lahuerta bg-blue-lahuerta text-white hover:shadow-md hover:brightness-110',
    glow: 'rgb(255 255 255 / 0.28)',
  },
  // Acción principal dentro del panel de Novedades (ej. Entendido): translúcido como `soft`, en el verde
  // azulado del recuadro.
  news: {
    className: 'border border-news-accent/40 bg-news-accent/15 text-news-accent hover:border-news-accent/70 hover:shadow-md',
    glow: 'rgb(var(--color-news-accent-rgb) / 0.28)',
  },
  // Acción secundaria dentro del panel de Novedades (ej. Ir a…, Ver tutorial): translúcido y más suave.
  newsOutline: {
    className: 'border border-news-accent/25 bg-news-accent/5 text-news-accent hover:border-news-accent/55 hover:shadow-md',
    glow: 'rgb(var(--color-news-accent-rgb) / 0.22)',
  },
};

const DISABLED_CLASS = 'border border-border-subtle bg-surface-low text-on-surface-muted cursor-not-allowed opacity-70';

/**
 * SpotlightButton — botón con el efecto de luz que sigue al cursor (mismo que AccessCard).
 *
 * Props:
 *   variant   — 'outline' (default) | 'cancel' | 'neutral' | 'danger' | 'warning' | 'soft' | 'primary' | 'news' | 'newsOutline'
 *   onClick, disabled, type, aria-*
 *   className — clases extra (tamaño / ancho)
 *   children  — contenido del botón
 */
export default function SpotlightButton({ variant = 'outline', className = '', disabled = false, type = 'button', children, ...rest }) {
  const buttonRef = useRef(null);
  const { className: variantClass, glow } = VARIANTS[variant];

  useSpotlight(buttonRef);

  return (
    <button
      ref={buttonRef}
      type={type}
      disabled={disabled}
      className={`group relative inline-flex items-center justify-center gap-1.5 overflow-hidden rounded-lg font-semibold transition-[border-color,box-shadow,color,filter] duration-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent ${disabled ? DISABLED_CLASS : variantClass} ${className}`}
      {...rest}
    >
      {!disabled && (
        <span
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 opacity-0 transition-opacity duration-200 group-hover:opacity-100"
          style={{ background: `radial-gradient(90px circle at var(--mx, 50%) var(--my, 50%), ${glow}, transparent 70%)` }}
        />
      )}
      <span className="relative inline-flex items-center gap-1.5">{children}</span>
    </button>
  );
}
