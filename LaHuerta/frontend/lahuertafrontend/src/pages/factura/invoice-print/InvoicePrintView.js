import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { QRCodeSVG } from 'qrcode.react';
import { ThemeProvider } from '@mui/material/styles';
import PrintOutlinedIcon from '@mui/icons-material/PrintOutlined';
import { billUrl } from '../../../constants/urls';
import SpotlightButton from '../../../components/SpotlightButton';
import BackButton from '../../../components/BackButton';
import { useDarkModeSync } from '../../../hooks/useDarkModeSync';
import { useAutoPrint } from '../../../hooks/useAutoPrint';
import { useDocumentTitle } from '../../../hooks/useDocumentTitle';
import { getBillFileName } from '../../../utils/billDownload';
import '../../../styles/print-invoice.css';
import logoLaHuerta from '../../../assets/logo-lahuerta-sin-fondo.png';
import { formatLocality, formatProvince, formatStreet } from '../../../utils/address';

const EMISOR = {
  nombre: 'LA HUERTA',
  razonSocial: 'ANTÚNEZ NICOLÁS SEBASTIAN',
  domicilio: 'Mercado Central de Buenos Aires',
  condicion: 'IVA Responsable Inscripto',
  cuit: '20-33116290-7',
  iibb: '20-33116290-7',
  inicioActividades: '01/05/2010',
};

const PUNTO_VENTA = 3;
const ITEMS_PER_PAGE = 15;
// Cada factura se imprime una vez por copia, cada una con su leyenda.
const COPIES = ['ORIGINAL', 'DUPLICADO', 'TRIPLICADO'];

const formatDateAR = (isoDate) => {
  if (!isoDate) return '';
  const [y, m, d] = isoDate.split('-');
  return `${d}/${m}/${y}`;
};

const padNumber = (n, length) => String(n || 0).padStart(length, '0');

const buildAfipQRUrl = (bill) => {
  const data = {
    ver: 1,
    fecha: bill.fecha,
    cuit: 20331162907,
    ptoVta: PUNTO_VENTA,
    tipoCmp: bill.tipo_factura.codigo_afip,
    nroCmp: bill.numero_comprobante,
    importe: parseFloat(bill.total),
    moneda: 'PES',
    ctz: 1,
    tipoDocRec: 80,
    nroDocRec: parseInt(bill.cliente.cuit.replace(/[-\s]/g, ''), 10),
    tipoCodAut: 'E',
    codAut: parseInt(bill.cae, 10),
  };
  return `https://www.afip.gob.ar/fe/qr/?p=${encodeURIComponent(btoa(JSON.stringify(data)))}`;
};

const InvoicePrintView = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const theme = useDarkModeSync();
  const [bill, setBill] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);
  // El título es el nombre que propone el navegador al guardar el PDF; se pone antes de imprimir.
  useDocumentTitle(bill ? getBillFileName(bill) : null);
  useAutoPrint({ ready: Boolean(bill), failed: loadFailed });

  useEffect(() => {
    axios.get(`${billUrl}${id}/`)
      .then((r) => setBill(r.data))
      .catch((error) => {
        console.error(error);
        setLoadFailed(true);
      })
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <ThemeProvider theme={theme}><div style={{ padding: 24 }}>Cargando factura…</div></ThemeProvider>;
  if (!bill) return <ThemeProvider theme={theme}><div style={{ padding: 24 }}>Factura no encontrada.</div></ThemeProvider>;

  const { cliente, tipo_factura, fecha, subtotal, total, items = [], numero_comprobante, cae, cae_vto, factura_asociada } = bill;

  // Solo las ND y NC muestran su factura: el remito del que sale una factura no se informa en ella.
  const associatedInvoice = factura_asociada?.tipo_factura?.codigo_afip != null ? factura_asociada : null;

  const netAmount = parseFloat(subtotal);
  const totalAmount = parseFloat(total);

  // Agrupa IVA por tasa para mostrar en totales
  const ivaGroups = items.reduce((groups, item) => {
    const net = (parseFloat(item.cantidad) || 0) * (parseFloat(item.precio_aplicado) || 0);
    const rate = parseFloat(item.iva_rate || 10.5);
    if (!groups[rate]) groups[rate] = { base: 0, iva: 0 };
    groups[rate].base += net;
    groups[rate].iva += net * rate / 100;
    return groups;
  }, {});

  const ptoVtaStr = padNumber(PUNTO_VENTA, 5);
  const nroCompStr = padNumber(numero_comprobante, 8);
  const qrUrl = buildAfipQRUrl(bill);

  const itemPages = [];
  for (let i = 0; i < Math.max(items.length, 1); i += ITEMS_PER_PAGE) {
    itemPages.push(items.slice(i, i + ITEMS_PER_PAGE));
  }

  return (
    <ThemeProvider theme={theme}>
    <div className="invoice-page">
      <div className="invoice-actions no-print flex-col sm:flex-row">
        {/* Imprimir a la izquierda y Volver a la derecha; en mobile, a lo ancho con Volver abajo. */}
        <SpotlightButton variant="primary" onClick={() => window.print()} className="w-full sm:w-auto px-5 py-2 text-sm">
          <PrintOutlinedIcon fontSize="small" /> Imprimir / Guardar PDF
        </SpotlightButton>
        <BackButton onClick={() => navigate('/bill')} label="Volver al listado" className="w-full sm:w-auto px-5 py-2 text-sm" data-tour="bill-back-to-list" />
      </div>

      {COPIES.map((copy, copyIdx) => itemPages.map((pageItems, pageIdx) => (
        <div
          key={`${copy}-${pageIdx}`}
          className={`invoice${copyIdx < COPIES.length - 1 || pageIdx < itemPages.length - 1 ? ' invoice-break' : ''}`}
        >
          <div className="invoice-original">{copy}</div>

          {/* Cabecera */}
          <div className="invoice-header">
            <div className="invoice-empresa">
              <img src={logoLaHuerta} alt="La Huerta" className="invoice-empresa-logo" />
              <div className="invoice-empresa-sub"><b>Razón Social:</b> {EMISOR.razonSocial}</div>
              <div className="invoice-empresa-sub"><b>Domicilio Comercial:</b> {EMISOR.domicilio}</div>
              <div className="invoice-empresa-sub"><b>Condición frente al IVA:</b> {EMISOR.condicion}</div>
            </div>

            <div className="invoice-tipo-box">
              <div className="invoice-tipo-letra">{tipo_factura?.abreviatura}</div>
              <div className="invoice-tipo-cod">COD. {padNumber(tipo_factura?.codigo_afip, 2)}</div>
            </div>

            <div className="invoice-titulo-col">
              <div className="invoice-titulo">Factura</div>
              <div className="invoice-numero-row">
                <span className="invoice-numero-label">Punto de Venta: </span>{ptoVtaStr}
                &nbsp;&nbsp;&nbsp;
                <span className="invoice-numero-label">Comp. Nro: </span>{nroCompStr}
              </div>
              <div className="invoice-fecha-row">
                <span className="invoice-numero-label">Fecha de Emisión: </span>{formatDateAR(fecha)}
              </div>
              <div className="invoice-fiscal-data">
                <div><b>CUIT:</b> {EMISOR.cuit}</div>
                <div><b>Ingresos Brutos:</b> {EMISOR.iibb}</div>
                <div><b>Fecha de Inicio de Actividades:</b> {EMISOR.inicioActividades}</div>
              </div>
            </div>
          </div>

          {/* Datos receptor */}
          <div className="invoice-receptor">
            <div className="invoice-receptor-col">
              <div className="invoice-receptor-row">
                <span className="invoice-label">CUIT:</span>
                <span className="invoice-value-line">{cliente?.cuit}</span>
              </div>
              <div className="invoice-receptor-row">
                <span className="invoice-label">Condición frente al IVA:</span>
                <span className="invoice-value-line">{cliente?.condicion_IVA?.descripcion}</span>
              </div>
              <div className="invoice-receptor-row">
                <span className="invoice-label">Condición de venta:</span>
                <span className="invoice-value-line">Cuenta Corriente</span>
              </div>
            </div>
            <div className="invoice-receptor-col">
              <div className="invoice-receptor-row">
                <span className="invoice-label">Apellido y Nombre / Razón Social:</span>
                <span className="invoice-value-line">{cliente?.razon_social}</span>
              </div>
              <div className="invoice-receptor-row">
                <span className="invoice-label">Domicilio Comercial:</span>
                <span className="invoice-value-line">
                  {[
                    formatStreet(cliente?.direccion),
                    formatLocality(cliente?.direccion),
                    formatProvince(cliente?.direccion?.provincia),
                  ].filter(Boolean).join(' - ')}
                </span>
              </div>
            </div>
          </div>

          {/* Referencia a factura original — solo para ND/NC; siempre en el DOM para mantener el grid */}
          <div className={`invoice-fac-asoc${!associatedInvoice ? ' invoice-fac-asoc--hidden' : ''}`}>
            {associatedInvoice && (
              <div className="invoice-receptor-row">
                <span className="invoice-label">Factura Asociada:</span>
                <span>
                  {associatedInvoice.tipo_factura?.abreviatura} N°&nbsp;
                  {String(PUNTO_VENTA).padStart(5, '0')}-{String(associatedInvoice.numero_comprobante).padStart(8, '0')}
                </span>
              </div>
            )}
          </div>

          {/* Tabla productos */}
          <div className="invoice-tabla-wrapper">
            <table className="invoice-tabla">
              <thead>
                <tr>
                  <th style={{ width: '18%' }}>PRODUCTO / SERVICIO</th>
                  <th style={{ width: '8%' }}>CANT.</th>
                  <th style={{ width: '10%' }}>U. MEDIDA</th>
                  <th style={{ width: '12%' }}>PRECIO UNIT.</th>
                  <th style={{ width: '8%' }}>% BONIF.</th>
                  <th style={{ width: '12%' }}>SUBTOTAL</th>
                  <th style={{ width: '10%' }}>ALÍC. IVA</th>
                  <th style={{ width: '12%' }}>SUBTOTAL C/IVA</th>
                </tr>
              </thead>
              <tbody>
                {pageItems.map((item, idx) => {
                  const qty = parseFloat(item.cantidad) || 0;
                  const unitPrice = parseFloat(item.precio_aplicado) || 0;
                  const subtotal = qty * unitPrice;
                  const ivaRate = parseFloat(item.iva_rate || 10.5) / 100;
                  const subtotalWithVat = subtotal * (1 + ivaRate);
                  const isBulk = item.tipo_venta?.descripcion?.toLowerCase() === 'bulto';
                  const unitMedida = isBulk
                    ? item.producto?.tipo_contenedor?.descripcion
                    : item.producto?.tipo_unidad?.descripcion;
                  return (
                    <tr key={idx}>
                      <td>{item.producto?.descripcion}</td>
                      <td>{qty}</td>
                      <td>{unitMedida || ''}</td>
                      <td>{unitPrice.toLocaleString('es-AR', { minimumFractionDigits: 2 })}</td>
                      <td>0,00</td>
                      <td>{subtotal.toLocaleString('es-AR', { minimumFractionDigits: 2 })}</td>
                      <td>{parseFloat(item.iva_rate || 10.5).toLocaleString('es-AR')}%</td>
                      <td>{subtotalWithVat.toLocaleString('es-AR', { minimumFractionDigits: 2 })}</td>
                    </tr>
                  );
                })}
                {Array.from({ length: Math.max(0, ITEMS_PER_PAGE - pageItems.length) }).map((_, i) => (
                  <tr key={`empty-${i}`}>
                    <td>&nbsp;</td>
                    <td></td><td></td><td></td><td></td><td></td><td></td><td></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Otros tributos */}
          <div className="invoice-tributos">
            <span><b>Cantidad de productos:</b> {items.length}</span>
            <span><b>Importe Otros Tributos:</b> $ 0,00</span>
          </div>

          {/* Totales */}
          <div className="invoice-totales">
            <div className="invoice-totales-row">
              <span>Importe Neto Gravado:</span>
              <span>$ {netAmount.toLocaleString('es-AR', { minimumFractionDigits: 2 })}</span>
            </div>
            {Object.entries(ivaGroups).map(([rate, { iva }]) => (
              <div key={rate} className="invoice-totales-row">
                <span>IVA {parseFloat(rate).toLocaleString('es-AR')}%:</span>
                <span>$ {iva.toLocaleString('es-AR', { minimumFractionDigits: 2 })}</span>
              </div>
            ))}
            <div className="invoice-totales-row total-final">
              <span>Importe Total:</span>
              <span>$ {totalAmount.toLocaleString('es-AR', { minimumFractionDigits: 2 })}</span>
            </div>
          </div>

          {/* Footer CAE + QR */}
          <div className="invoice-footer-cae">
            <div className="invoice-footer-left">
              <div className="invoice-footer-qr">
                <QRCodeSVG value={qrUrl} size={80} />
              </div>
              <div className="invoice-footer-afip">
                <div className="invoice-footer-arca-box">
                  <div className="invoice-footer-arca-title">ARCA</div>
                  <div className="invoice-footer-arca-sub">Agencia de Recaudación<br />y Control Aduanero</div>
                </div>
              </div>
            </div>
            <div className="invoice-footer-pagina">
              Hoja {pageIdx + 1} de {itemPages.length}
            </div>
            <div className="invoice-footer-cae-data">
              <div className="invoice-footer-cae-row"><b>CAE N°:</b> {cae}</div>
              <div className="invoice-footer-cae-row"><b>Fecha de Vto. de CAE:</b> {formatDateAR(cae_vto)}</div>
            </div>
          </div>
        </div>
      )))}
    </div>
    </ThemeProvider>
  );
};

export default InvoicePrintView;
