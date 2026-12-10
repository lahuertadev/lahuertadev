import React from 'react';
import PageHeader from '../../../components/PageHeader';

/**
 * Encabezado de las pantallas de carga de compras: breadcrumbs y Volver (PageHeader, como el resto de
 * los formularios), y debajo "COMPRAS" + título + subtítulo.
 * En mobile Volver no va arriba: va abajo de todo, en FormActions (onBack).
 *
 * Props:
 *   breadcrumbs — [{ label, path }] (ver PageHeader)
 *   title       — título principal
 *   subtitle    — texto descriptivo debajo del título (opcional)
 *   onBack      — acción del botón Volver
 */
const BuyPageHeader = ({ breadcrumbs, title, subtitle, onBack }) => (
  <div className="mb-6">
    <PageHeader breadcrumbs={breadcrumbs} onBack={onBack} />

    <div className="mt-6">
      <p className="text-[0.6875rem] font-bold uppercase tracking-wider text-accent">Compras</p>
      <h1 className="mt-1 text-2xl sm:text-3xl font-bold tracking-tight text-on-surface">{title}</h1>
      {subtitle && <p className="mt-1 text-sm text-on-surface-muted">{subtitle}</p>}
    </div>
  </div>
);

export default BuyPageHeader;
