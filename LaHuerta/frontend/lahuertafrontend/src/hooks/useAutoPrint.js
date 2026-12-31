import { useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';

// Parámetro de la URL de la vista de un comprobante que abre el diálogo de impresión apenas carga.
export const AUTO_PRINT_PARAM = 'print';

// Mensajes que la vista le manda a la pantalla que la abrió en un iframe (ver utils/billDownload.js).
export const PRINT_MESSAGES = {
  started: 'bill-print-started',
  done: 'bill-print-done',
  failed: 'bill-print-failed',
};

const notifyParent = (type) => {
  if (window.parent !== window) window.parent.postMessage({ type }, window.location.origin);
};

const waitForImages = () => Promise.all(
  Array.from(document.images)
    .filter((image) => !image.complete)
    .map((image) => new Promise((resolve) => {
      image.addEventListener('load', resolve, { once: true });
      image.addEventListener('error', resolve, { once: true });
    })),
);

/**
 * Con ?print=1 en la URL, abre el diálogo de impresión (Imprimir / Guardar PDF) cuando el comprobante
 * terminó de cargar, como el botón de la vista. Lo usa la descarga desde el listado de Facturación (DEV-140).
 *
 * @param {boolean} ready — el comprobante ya está en pantalla
 * @param {boolean} failed — no se pudo cargar el comprobante
 */
export const useAutoPrint = ({ ready, failed }) => {
  const [searchParams] = useSearchParams();
  const autoPrint = searchParams.get(AUTO_PRINT_PARAM) === '1';

  useEffect(() => {
    if (!autoPrint) return undefined;
    if (failed) {
      notifyParent(PRINT_MESSAGES.failed);
      return undefined;
    }
    if (!ready) return undefined;

    let cancelled = false;
    const handleAfterPrint = () => notifyParent(PRINT_MESSAGES.done);
    window.addEventListener('afterprint', handleAfterPrint);
    waitForImages().then(() => {
      if (cancelled) return;
      notifyParent(PRINT_MESSAGES.started);
      window.print();
    });
    return () => {
      cancelled = true;
      window.removeEventListener('afterprint', handleAfterPrint);
    };
  }, [autoPrint, ready, failed]);
};
