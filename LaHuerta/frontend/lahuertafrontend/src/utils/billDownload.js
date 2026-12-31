import { AUTO_PRINT_PARAM, PRINT_MESSAGES } from '../hooks/useAutoPrint';

/**
 * Nombre del PDF de un comprobante: "<tipo> <cliente> <dd-mm-aa>", ej. "Remito Kona 30-12-26" o
 * "Factura A Kona 30-12-26". Sin las barras ni los caracteres que no van en un nombre de archivo.
 */
export const getBillFileName = (bill) => {
  const [year, month, day] = (bill.fecha || '').split('-');
  const date = year ? `${day}-${month}-${year.slice(-2)}` : '';
  return [bill.tipo_factura?.descripcion, bill.cliente?.razon_social, date]
    .filter(Boolean)
    .join(' ')
    .replace(/[\\/:*?"<>|]/g, '-')
    .replace(/\s+/g, ' ')
    .trim();
};

// Si la vista no llega a abrir el diálogo en este tiempo (no cargó, se cortó la conexión), se da por fallida.
const LOAD_TIMEOUT_MS = 30000;

/**
 * Descarga un comprobante (factura o remito) sin salir de la pantalla: carga su vista de impresión en un
 * iframe oculto, que abre el mismo diálogo "Imprimir / Guardar PDF" que el botón de la vista.
 * La vista del remito redirige sola a la de la factura si el comprobante tiene CAE.
 *
 * Mientras tanto la pestaña lleva el nombre del PDF (el navegador puede tomar el de la pestaña o el de la
 * vista, que ya lo tiene): se pone antes de imprimir, porque el diálogo frena la pantalla.
 *
 * @param {number} id — id del comprobante
 * @param {string} [fileName] — nombre del PDF (ver getBillFileName)
 * @returns {Promise<void>} se resuelve al cerrar el diálogo; se rechaza si el comprobante no cargó
 */
export const downloadBill = (id, fileName) => new Promise((resolve, reject) => {
  const iframe = document.createElement('iframe');
  iframe.title = 'Descarga del comprobante';
  iframe.setAttribute('aria-hidden', 'true');
  Object.assign(iframe.style, { position: 'fixed', right: '0', bottom: '0', width: '0', height: '0', border: '0' });

  let timeoutId;
  const previousTitle = document.title;
  const cleanup = () => {
    clearTimeout(timeoutId);
    document.title = previousTitle;
    window.removeEventListener('message', handleMessage);
    iframe.remove();
  };
  const fail = () => {
    cleanup();
    reject(new Error('No se pudo descargar el comprobante.'));
  };
  function handleMessage(event) {
    if (event.source !== iframe.contentWindow || event.origin !== window.location.origin) return;
    const { type } = event.data || {};
    if (type === PRINT_MESSAGES.started) clearTimeout(timeoutId);
    if (type === PRINT_MESSAGES.done) {
      cleanup();
      resolve();
    }
    if (type === PRINT_MESSAGES.failed) fail();
  }

  if (fileName) document.title = fileName;
  window.addEventListener('message', handleMessage);
  timeoutId = setTimeout(fail, LOAD_TIMEOUT_MS);
  iframe.src = `/bill/detail/${id}?${AUTO_PRINT_PARAM}=1`;
  document.body.appendChild(iframe);
});
