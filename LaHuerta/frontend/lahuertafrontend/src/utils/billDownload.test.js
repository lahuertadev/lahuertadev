import { downloadBill, getBillFileName } from './billDownload';
import { PRINT_MESSAGES } from '../hooks/useAutoPrint';

const currentIframe = () => document.querySelector('iframe');

const sendFromIframe = (type) => {
  window.dispatchEvent(new MessageEvent('message', {
    data: { type }, origin: window.location.origin, source: currentIframe().contentWindow,
  }));
};

afterEach(() => {
  jest.useRealTimers();
  document.querySelectorAll('iframe').forEach((iframe) => iframe.remove());
});

test('carga la vista del comprobante con ?print=1 en un iframe oculto', () => {
  downloadBill(5);

  expect(currentIframe().getAttribute('src')).toBe('/bill/detail/5?print=1');
  expect(currentIframe().style.width).toBe('0px');
});

test('se resuelve y saca el iframe cuando se cierra el diálogo de impresión', async () => {
  const download = downloadBill(5);

  sendFromIframe(PRINT_MESSAGES.started);
  sendFromIframe(PRINT_MESSAGES.done);

  await expect(download).resolves.toBeUndefined();
  expect(currentIframe()).toBeNull();
});

test('se rechaza con un mensaje si el comprobante no cargó', async () => {
  const download = downloadBill(5);

  sendFromIframe(PRINT_MESSAGES.failed);

  await expect(download).rejects.toThrow('No se pudo descargar el comprobante.');
  expect(currentIframe()).toBeNull();
});

test('ignora los mensajes que no vienen de su iframe', async () => {
  const download = downloadBill(5);
  const onSettled = jest.fn();
  download.then(onSettled, onSettled);

  window.dispatchEvent(new MessageEvent('message', { data: { type: PRINT_MESSAGES.done }, origin: window.location.origin, source: window }));
  await Promise.resolve();

  expect(onSettled).not.toHaveBeenCalled();
  expect(currentIframe()).not.toBeNull();
});

test('si la vista no llega a abrir el diálogo, se da por fallida', async () => {
  jest.useFakeTimers();
  const download = downloadBill(5);

  jest.advanceTimersByTime(30000);

  await expect(download).rejects.toThrow('No se pudo descargar el comprobante.');
});

test('una vez abierto el diálogo, no se corta aunque tarde en cerrarse', async () => {
  jest.useFakeTimers();
  const download = downloadBill(5);
  const onSettled = jest.fn();
  download.then(onSettled, onSettled);

  sendFromIframe(PRINT_MESSAGES.started);
  jest.advanceTimersByTime(120000);
  await Promise.resolve();

  expect(onSettled).not.toHaveBeenCalled();
  expect(currentIframe()).not.toBeNull();
});

describe('getBillFileName', () => {
  const bill = (description, client, date = '2026-12-30') => ({
    fecha: date, tipo_factura: { descripcion: description }, cliente: { razon_social: client },
  });

  test('arma "<tipo> <cliente> <dd-mm-aa>"', () => {
    expect(getBillFileName(bill('Remito', 'Kona'))).toBe('Remito Kona 30-12-26');
    expect(getBillFileName(bill('Factura A', 'Kona'))).toBe('Factura A Kona 30-12-26');
    expect(getBillFileName(bill('Nota de Crédito B', 'Clöe S.A.', '2027-01-05'))).toBe('Nota de Crédito B Clöe S.A. 05-01-27');
  });

  test('saca los caracteres que no van en un nombre de archivo', () => {
    expect(getBillFileName(bill('Remito', 'Frutas/Verduras: "Juan"'))).toBe('Remito Frutas-Verduras- -Juan- 30-12-26');
  });

  test('sin algún dato arma el nombre con lo que hay', () => {
    expect(getBillFileName({ fecha: '2026-12-30', tipo_factura: { descripcion: 'Remito' }, cliente: null })).toBe('Remito 30-12-26');
  });
});

test('mientras se descarga la pestaña lleva el nombre del PDF, y después vuelve al título anterior', async () => {
  document.title = 'La Huerta';
  const download = downloadBill(5, 'Remito Kona 30-12-26');

  expect(document.title).toBe('Remito Kona 30-12-26');

  sendFromIframe(PRINT_MESSAGES.started);
  sendFromIframe(PRINT_MESSAGES.done);
  await download;
  expect(document.title).toBe('La Huerta');
});

test('si la descarga falla también vuelve al título anterior', async () => {
  document.title = 'La Huerta';
  const download = downloadBill(5, 'Remito Kona 30-12-26');

  sendFromIframe(PRINT_MESSAGES.failed);

  await expect(download).rejects.toThrow();
  expect(document.title).toBe('La Huerta');
});
