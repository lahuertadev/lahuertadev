import React from 'react';
import { Outlet } from 'react-router-dom';
import TutorialGuide from '../TutorialGuide';
import { TutorialProvider } from '../../context/TutorialContext';

/**
 * TutorialLayout — ruta de las pantallas con sesión: la app (con su menú) y las vistas de impresión
 * de los comprobantes, que quedan fuera del layout de la app. El tutorial en curso vive acá, así no se
 * pierde al pasar de una a otra (ej. el tutorial de Facturación sigue en el comprobante recién generado
 * y vuelve al listado). El botón de tutoriales sigue solo en la app (App.js).
 * Va dentro de RequireAuth porque necesita el usuario logueado y el router.
 */
export default function TutorialLayout() {
  return (
    <TutorialProvider>
      <Outlet />
      <TutorialGuide />
    </TutorialProvider>
  );
}
