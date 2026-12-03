import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import useMediaQuery from '@mui/material/useMediaQuery';
import { buyUrl } from '../../../constants/urls';
import { HOME, PROVEEDORES } from '../../../constants/breadcrumbs';
import { formatCurrency } from '../../../utils/currency';
import { formatDate } from '../../../utils/date';
import { extractErrorMessage } from '../../../utils/errors';
import AlertDialog from '../../../components/DialogAlert';
import { useToast } from '../../../context/ToastContext';
import CancelBuyMessage from '../shared/CancelBuyMessage';
import BackButton from '../../../components/BackButton';
import PageHeader from '../../../components/PageHeader';
import DeleteButton from '../../../components/DeleteButton';
import EditButton from '../../../components/EditButton';
import ReasonField from '../../../components/ReasonField';
import StatusBadge from '../../../components/StatusBadge';
import BusinessIcon from '@mui/icons-material/BusinessOutlined';
import ReceiptLongIcon from '@mui/icons-material/ReceiptLongOutlined';
import ShoppingCartIcon from '@mui/icons-material/ShoppingCartOutlined';
import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import PaymentsIcon from '@mui/icons-material/PaymentsOutlined';
import BlockIcon from '@mui/icons-material/Block';
import { CancelledBadge, FallenCheckBadge } from '../../pago_compra/shared/OnAccountBadge';
import { isCancelledPayment, hasFallenCheck } from '../../../constants/purchasePaymentTypes';
import { BADGE_COLORS } from '../../../constants/badgeColors';
import Badge from '../../../components/Badge';
import { PAYMENT_STATUS_CONFIG } from '../../../constants/grid/Compra';
import { CANCEL_BUY_REASON, isCancelledBuy } from '../../../constants/buy';


const labelCls = 'block text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider mb-1.5';

// danger: la sección de la anulación, con el ícono y el borde en rojo.
const SectionCard = ({ icon, title, children, cols = 3, danger = false }) => (
  <section className="space-y-3">
    <div className="flex items-center gap-2 px-1">
      <span className={danger ? 'text-red-500' : 'text-blue-lahuerta'}>{icon}</span>
      <h2 className="text-base font-semibold text-on-surface">{title}</h2>
    </div>
    <div className={`bg-surface-card p-6 rounded-xl shadow-sm border ${danger ? 'border-red-500/40' : 'border-border-subtle'} grid grid-cols-1 md:grid-cols-${cols} gap-6`}>
      {children}
    </div>
  </section>
);

const Field = ({ label, value }) => (
  <div className="flex flex-col gap-1">
    <span className={labelCls}>{label}</span>
    <span className="text-sm text-on-surface">{value || '—'}</span>
  </div>
);

const CompraDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const isMobile = useMediaQuery('(max-width:600px)');
  const [compra, setCompra] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [reason, setReason] = useState('');
  const { showToast } = useToast();

  const closeConfirm = () => {
    setConfirmOpen(false);
    setReason('');
  };

  // Anular (borrado lógico, DEV-159): la compra queda como registro con estado Anulada y el motivo.
  const handleCancel = async () => {
    try {
      const response = await axios.post(`${buyUrl}${id}/cancel/`, { motivo: reason.trim() });
      setCompra(response.data);
      showToast('La compra se anuló correctamente.');
    } catch (err) {
      console.error('Error anulando la compra:', err);
      showToast(extractErrorMessage(err, 'No se pudo anular la compra.'), { variant: 'error' });
    } finally {
      closeConfirm();
    }
  };

  useEffect(() => {
    const fetchCompra = async () => {
      try {
        const response = await axios.get(`${buyUrl}${id}/`);
        setCompra(response.data);
      } catch (err) {
        console.error('Error cargando compra:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    if (id) fetchCompra();
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-12 h-12 border-4 border-t-4 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (error || !compra) {
    return (
      <div className="w-full max-w-7xl mx-auto space-y-8 pb-12">
        <p className="text-sm text-red-500">Error al cargar la compra.</p>
        <button
          onClick={() => navigate('/buy')}
          className="flex items-center gap-2 text-sm text-on-surface-muted hover:text-accent transition-colors"
        >
          <ArrowBackIcon sx={{ fontSize: 16 }} /> Volver al listado
        </button>
      </div>
    );
  }

  const statusCfg = PAYMENT_STATUS_CONFIG[compra.payment_status] || { label: compra.payment_status || '—', ...BADGE_COLORS.gray };
  const number = String(compra.id).padStart(8, '0');
  const cancelled = isCancelledBuy(compra);

  return (
    <div className="w-full max-w-7xl mx-auto space-y-8 pb-12">

      <PageHeader
        breadcrumbs={[
          { label: HOME.label, path: HOME.path },
          { label: PROVEEDORES.label, path: PROVEEDORES.path },
          { label: 'Compras', path: '/buy' },
          { label: `N° ${number}` },
        ]}
        onBack={() => navigate('/buy')}
      />

      {/* Anulación (solo si está anulada): lo primero que se ve de una compra anulada, con la fecha y el motivo. */}
      {cancelled && (
        <SectionCard icon={<BlockIcon sx={{ fontSize: 20 }} />} title="Anulación" danger>
          <div className="flex flex-col gap-1">
            <span className={labelCls}>Estado</span>
            <StatusBadge tone="danger" label="Compra anulada" />
          </div>
          <Field label="Fecha de anulación" value={compra.fecha_anulacion && formatDate(compra.fecha_anulacion)} />
          <Field label="Motivo" value={compra.motivo_anulacion} />
          <p className="md:col-span-3 text-sm text-on-surface-muted">
            Queda como registro: no cuenta para la cuenta corriente del proveedor, y lo que le aplicaban sus pagos
            vigentes quedó a cuenta.
          </p>
        </SectionCard>
      )}

      {/* 1. Datos generales */}
      <SectionCard icon={<BusinessIcon sx={{ fontSize: 20 }} />} title="Datos de la Compra">
        <Field label="N° Compra" value={number} />
        <Field label="Fecha" value={formatDate(compra.fecha)} />
        <Field label="Proveedor" value={compra.proveedor?.nombre} />
      </SectionCard>

      {/* 2. Importes */}
      <SectionCard icon={<ReceiptLongIcon sx={{ fontSize: 20 }} />} title="Importes">
        <div className="flex flex-col gap-1">
          <span className={labelCls}>Importe total</span>
          <span className="text-sm font-semibold text-on-surface">{formatCurrency(compra.importe)}</span>
        </div>
        <Field label="Seña" value={formatCurrency(compra.senia)} />
        <div className="flex flex-col gap-1">
          <span className={labelCls}>Saldo pendiente</span>
          <span className="text-sm font-semibold text-on-surface">{formatCurrency(compra.outstanding_balance)}</span>
        </div>
        <div className="flex flex-col gap-1">
          <span className={labelCls}>Estado de pago</span>
          <Badge color={statusCfg} label={statusCfg.label} />
        </div>
      </SectionCard>

      {/* 3. Productos */}
      {compra.items?.length > 0 && (
        <SectionCard icon={<ShoppingCartIcon sx={{ fontSize: 20 }} />} title="Productos" cols={1}>
          <div className="space-y-3">
            {compra.items.map((item) => (
              <div key={item.id} className="flex items-center justify-between py-2 border-b border-border-subtle last:border-0">
                <div>
                  <p className="text-sm font-medium text-on-surface">{item.producto?.descripcion}</p>
                  <p className="text-xs text-on-surface-muted">
                    {item.cantidad_producto} u. × {formatCurrency(item.precio_bulto)}
                    {item.tipo_venta?.descripcion && ` — ${item.tipo_venta.descripcion}`}
                  </p>
                </div>
                <p className="text-sm font-semibold text-on-surface">
                  {formatCurrency(item.cantidad_producto * item.precio_bulto)}
                </p>
              </div>
            ))}
          </div>
        </SectionCard>
      )}

      {/* 4. Pagos que cubren la compra (un pago puede cubrir varias compras: se muestra lo aplicado a esta).
          Los anulados se listan como registro, tachados: no cuentan para lo pagado. Si se cayó un cheque del
          pago (que sigue vigente), se avisa con la etiqueta del cheque. */}
      <SectionCard icon={<PaymentsIcon sx={{ fontSize: 20 }} />} title="Pagos" cols={1}>
        {compra.payments?.length > 0 ? (
          <div className="space-y-3">
            {compra.payments.map((payment) => (
              <div
                key={payment.id}
                role="button"
                tabIndex={0}
                onClick={() => navigate(`/purchase-payment/detail/${payment.id}`)}
                onKeyDown={(e) => { if (e.key === 'Enter') navigate(`/purchase-payment/detail/${payment.id}`); }}
                className="flex flex-col gap-1 py-2 border-b border-border-subtle last:border-0 cursor-pointer hover:bg-surface-low transition-colors sm:flex-row sm:items-center sm:justify-between"
              >
                <div>
                  <p className="flex flex-wrap items-center gap-2 text-sm font-medium text-blue-lahuerta">
                    Pago N° {String(payment.id).padStart(8, '0')}
                    {isCancelledPayment(payment) && <CancelledBadge />}
                    {hasFallenCheck(payment) && <FallenCheckBadge state={payment.fallen_check} />}
                  </p>
                  <p className="text-xs text-on-surface-muted">{formatDate(payment.fecha_pago)} · {payment.tipo_pago}</p>
                </div>
                <div className="sm:text-right">
                  <p className={`text-sm font-semibold ${isCancelledPayment(payment) ? 'text-on-surface-muted line-through' : 'text-on-surface'}`}>
                    {formatCurrency(payment.importe_aplicado)}
                  </p>
                  {parseFloat(payment.importe_aplicado) !== parseFloat(payment.importe_abonado) && (
                    <p className="text-xs text-on-surface-muted">de un pago de {formatCurrency(payment.importe_abonado)}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <span className="text-sm text-on-surface-muted">Todavía no tiene pagos.</span>
        )}
      </SectionCard>

      {/* Acciones: en desktop abajo a la derecha (Volver va arriba, en PageHeader; Anular está en el listado);
          en mobile a lo ancho, con Anular y Editar arriba y Volver abajo de todo. Una compra anulada no se
          edita ni se vuelve a anular. */}
      <div className="flex flex-col-reverse gap-3 pt-6 border-t border-border-subtle sm:flex-row sm:items-center sm:justify-end sm:gap-4">
        <div className="sm:hidden">
          <BackButton onClick={() => navigate('/buy')} className="w-full px-6 py-2.5 text-sm" />
        </div>
        {!cancelled && isMobile && (
          <DeleteButton onClick={() => setConfirmOpen(true)} label="Anular" icon={BlockIcon} />
        )}
        {!cancelled && (
          <EditButton onClick={() => navigate(`/buy/edit/${id}`)} label="Editar compra" />
        )}
      </div>

      <AlertDialog
        open={confirmOpen}
        title="Anular compra"
        message={(
          <>
            <CancelBuyMessage buy={compra} />
            <ReasonField value={reason} onChange={setReason} {...CANCEL_BUY_REASON} />
          </>
        )}
        confirmLabel={<><BlockIcon sx={{ fontSize: 16 }} /> Anular compra</>}
        confirmDisabled={!reason.trim()}
        onConfirm={handleCancel}
        onCancel={closeConfirm}
      />

    </div>
  );
};

export default CompraDetail;
