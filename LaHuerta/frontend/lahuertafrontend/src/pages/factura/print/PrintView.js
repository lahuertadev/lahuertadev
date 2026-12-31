import React, { useEffect, useState } from 'react';
import { useParams, useNavigate, useLocation } from 'react-router-dom';
import axios from 'axios';
import { ThemeProvider } from '@mui/material/styles';
import PrintOutlinedIcon from '@mui/icons-material/PrintOutlined';
import { billUrl } from '../../../constants/urls';
import SpotlightButton from '../../../components/SpotlightButton';
import BackButton from '../../../components/BackButton';
import { useDarkModeSync } from '../../../hooks/useDarkModeSync';
import { useAutoPrint } from '../../../hooks/useAutoPrint';
import { useDocumentTitle } from '../../../hooks/useDocumentTitle';
import { getBillFileName } from '../../../utils/billDownload';
import '../../../styles/print-remito.css';
import logoLaHuerta from '../../../assets/logo-lahuerta-sin-fondo.png';
import { formatLocality, formatStreet } from '../../../utils/address';

const LA_HUERTA = {
  nombre: 'La Huerta',
  propietario: 'de Nicolás Sebastián Antúnez',
  direccion: 'Mercado Central de Buenos Aires',
  email: 'nantunez@distribuidoralahuerta.com',
  tel: '11-3364-5235',
  condicion: 'IVA RESPONSABLE INSCRIPTO',
};

const formatDateAR = (isoDate) => {
  if (!isoDate) return '  /  /  ';
  const [y, m, d] = isoDate.split('-');
  return `${d}/${m}/${y}`;
};

// Renglones por hoja: con 28 entra la firma en un A4 impreso (ver el margen del pie en print-remito.css).
const ITEMS_PER_PAGE = 28;
// Cada remito se imprime una vez por copia, cada una con su leyenda.
const COPIES = ['ORIGINAL', 'DUPLICADO'];

const BillPrintView = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const theme = useDarkModeSync();
  const [bill, setBill] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);
  // El título es el nombre que propone el navegador al guardar el PDF; se pone antes de imprimir.
  useDocumentTitle(bill ? getBillFileName(bill) : null);
  useAutoPrint({ ready: Boolean(bill), failed: loadFailed });

  useEffect(() => {
    axios.get(`${billUrl}${id}/`)
      .then((r) => {
        if (r.data.cae) {
          // Conserva ?print=1 de la descarga desde el listado.
          navigate(`/bill/invoice/${id}${location.search}`, { replace: true });
          return;
        }
        setBill(r.data);
      })
      .catch((error) => {
        console.error(error);
        setLoadFailed(true);
      })
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <ThemeProvider theme={theme}><div className="print-loading">Cargando remito…</div></ThemeProvider>;
  if (!bill) return <ThemeProvider theme={theme}><div className="print-loading">Remito no encontrado.</div></ThemeProvider>;

  const { cliente, tipo_factura, fecha, total, items = [] } = bill;
  const billNumber = String(bill.numero_comprobante || bill.id).padStart(8, '0');
  const [serie, numero] = ['00001', billNumber.slice(-4)];

  const itemPages = [];
  for (let i = 0; i < Math.max(items.length, 1); i += ITEMS_PER_PAGE) {
    itemPages.push(items.slice(i, i + ITEMS_PER_PAGE));
  }

  return (
    <ThemeProvider theme={theme}>
    <div className="remito-page">
      {/* Botones de acción (no se imprimen) */}
      <div className="print-actions no-print flex-col sm:flex-row">
        {/* Imprimir a la izquierda y Volver a la derecha; en mobile, a lo ancho con Volver abajo. */}
        <SpotlightButton variant="primary" onClick={() => window.print()} className="w-full sm:w-auto px-5 py-2 text-sm">
          <PrintOutlinedIcon fontSize="small" /> Imprimir / Guardar PDF
        </SpotlightButton>
        <BackButton onClick={() => navigate('/bill')} label="Volver al listado" className="w-full sm:w-auto px-5 py-2 text-sm" data-tour="bill-back-to-list" />
      </div>

      {/* ══════════════════ REMITO ══════════════════ */}
      {COPIES.map((copy, copyIdx) => itemPages.map((pageItems, pageIdx) => (
      <div
        key={`${copy}-${pageIdx}`}
        className={`remito-sheet${copyIdx < COPIES.length - 1 || pageIdx < itemPages.length - 1 ? ' remito-break' : ''}`}
      >
      <div className="remito">
        {/* CABECERA */}
        <div className="remito-header">
          {/* Columna izquierda: datos de La Huerta */}
          <div className="remito-empresa">
            <div className="remito-empresa-nombre">
              <img src={logoLaHuerta} alt="La Huerta" className="remito-empresa-logo" />
              {LA_HUERTA.nombre}
            </div>
            <div className="remito-empresa-sub">{LA_HUERTA.propietario}</div>
            <div className="remito-empresa-sub">{LA_HUERTA.direccion}</div>
            <div className="remito-empresa-sub">Email: {LA_HUERTA.email}</div>
            <div className="remito-empresa-sub">Tel: {LA_HUERTA.tel}</div>
          </div>

          {/* Centro: tipo de comprobante */}
          <div className="remito-tipo-box">
            <div className="remito-tipo-letra">{tipo_factura?.abreviatura || 'X'}</div>
            <div className="remito-tipo-sub">Documento No Válido como Factura</div>
          </div>

          {/* Columna derecha: título + número + fecha */}
          <div className="remito-titulo-col">
            <div className="remito-titulo-row">
              <span className="remito-copia">{copy}</span>
              <div className="remito-titulo">REMITO</div>
            </div>
            <div className="remito-numero">N° {serie} - {numero}</div>
            <div className="remito-fecha-box">
              <span className="remito-fecha-label">FECHA</span>
              <span className="remito-fecha-val">{formatDateAR(fecha)}</span>
            </div>
          </div>
        </div>

        {/* Condición del emisor */}
        <div className="remito-condicion-emisor">{LA_HUERTA.condicion}</div>

        {/* Datos del receptor */}
        <div className="remito-receptor">
          <div className="remito-receptor-row">
            <span className="remito-label">Señor(es):</span>
            <span className="remito-value remito-value-line">{cliente?.razon_social}</span>
          </div>
          <div className="remito-receptor-row">
            <span className="remito-label">Domicilio:</span>
            <span className="remito-value remito-value-line">{formatStreet(cliente?.direccion)}</span>
          </div>
          <div className="remito-receptor-row">
            <span className="remito-label">Localidad:</span>
            <span className="remito-value remito-value-line">{formatLocality(cliente?.direccion)}</span>
          </div>
        </div>

        {/* Tabla de productos */}
        <table className="remito-tabla">
          <thead>
            <tr>
              <th className="remito-tabla-cant">CANT.</th>
              <th className="remito-tabla-desc">DESCRIPCION</th>
              <th className="remito-tabla-unit">PRECIO UNIT.</th>
              <th className="remito-tabla-subtotal">SUBTOTAL</th>
            </tr>
          </thead>
          <tbody>
            {pageItems.map((it, idx) => {
              const qty = parseFloat(it.cantidad) || 0;
              const price = parseFloat(it.precio_aplicado) || 0;
              const subtotal = qty * price;
              const isBulk = it.tipo_venta?.descripcion?.toLowerCase() === 'bulto';
              const tipoLabel = isBulk
                ? it.producto?.tipo_contenedor?.abreviacion
                : it.producto?.tipo_unidad?.abreviacion;
              return (
                <tr key={idx} className="remito-tabla-row">
                  <td className="remito-tabla-cant-cell">
                    {it.cantidad}{tipoLabel && <span className="remito-cant-tipo">&nbsp;{tipoLabel}</span>}
                  </td>
                  <td className="remito-tabla-desc-cell">{it.producto?.descripcion}</td>
                  <td className="remito-tabla-unit-cell">
                    ${price.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </td>
                  <td className="remito-tabla-subtotal-cell">
                    ${subtotal.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </td>
                </tr>
              );
            })}
            {/* Filas vacías para completar el remito */}
            {Array.from({ length: Math.max(0, ITEMS_PER_PAGE - pageItems.length) }).map((_, i) => (
              <tr key={`empty-${i}`} className="remito-tabla-row">
                <td className="remito-tabla-cant-cell">&nbsp;</td>
                <td className="remito-tabla-desc-cell">&nbsp;</td>
                <td className="remito-tabla-unit-cell">&nbsp;</td>
                <td className="remito-tabla-subtotal-cell">&nbsp;</td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* Total */}
        <div className="remito-total-row">
          <span className="remito-total-productos">Productos: {items.length}</span>
          {itemPages.length > 1 ? (
            <span className="remito-hoja-indicator">Hoja {pageIdx + 1} de {itemPages.length}</span>
          ) : <span />}
          <div className="remito-total-amount">
            <span className="remito-total-label">TOTAL</span>
            <span className="remito-total-value">$ {parseFloat(total).toLocaleString('es-AR', { minimumFractionDigits: 2 })}</span>
          </div>
        </div>

        {/* Firma */}
        <div className="remito-footer remito-footer-spacer">
          <div className="remito-footer-col">
            <div className="remito-footer-line"></div>
            <div className="remito-footer-label">FIRMA</div>
          </div>
          <div className="remito-footer-col">
            <div className="remito-footer-line"></div>
            <div className="remito-footer-label">ACLARACIÓN</div>
          </div>
        </div>
      </div>
      </div>
      )))}
    </div>
    </ThemeProvider>
  );
};

export default BillPrintView;
