import { useEffect } from 'react';

/**
 * Cambia el título de la pestaña mientras la pantalla está abierta y lo restaura al salir.
 * En las vistas de impresión es el nombre que el navegador propone al guardar el PDF.
 *
 * @param {string|null} title — sin título no cambia nada (ej. mientras carga)
 */
export const useDocumentTitle = (title) => {
  useEffect(() => {
    if (!title) return undefined;
    const previousTitle = document.title;
    document.title = title;
    return () => {
      document.title = previousTitle;
    };
  }, [title]);
};
