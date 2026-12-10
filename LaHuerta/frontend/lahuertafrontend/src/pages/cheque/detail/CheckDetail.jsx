import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { checkUrl } from '../../../constants/urls';
import { formatCurrency } from '../../../utils/currency';
import { formatDate } from '../../../utils/date';
import ReceiptIcon from '@mui/icons-material/Receipt';
import CalendarTodayIcon from '@mui/icons-material/CalendarTodayOutlined';
import PersonIcon from '@mui/icons-material/PersonOutline';
import PaymentsIcon from '@mui/icons-material/PaymentsOutlined';
import { BADGE_COLORS } from '../../../constants/badgeColors';
import Badge from '../../../components/Badge';
import BackButton from '../../../components/BackButton';
import PageHeader from '../../../components/PageHeader';
import { CHECK_STATE_CONFIG } from '../../../constants/grid/Check';
import DetailSection, { DetailField, detailLabelCls } from '../../../components/DetailSection';


const CheckDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [check, setCheck] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchCheck = async () => {
      try {
        const response = await axios.get(`${checkUrl}${id}/`);
        setCheck(response.data);
      } catch (err) {
        console.error('Error cargando cheque:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    if (id) fetchCheck();
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-12 h-12 border-4 border-t-4 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (error || !check) {
    return (
      <div className="w-full max-w-5xl mx-auto space-y-8 pb-12">
        <p className="text-sm text-red-500">Error al cargar el cheque.</p>
        <BackButton onClick={() => navigate('/check')} label="Volver al listado" />
      </div>
    );
  }

  const estadoDesc = check.estado?.descripcion || '';
  const stateCfg = CHECK_STATE_CONFIG[estadoDesc] || { label: estadoDesc || '—', ...BADGE_COLORS.gray };
  const isOverdue = estadoDesc === 'EN_CARTERA' && check.fecha_deposito && new Date(check.fecha_deposito) < new Date();

  return (
    <div className="w-full max-w-5xl mx-auto space-y-8 pb-12">

      <PageHeader
        breadcrumbs={[
          { label: 'Inicio', path: '/' },
          { label: 'Cheques', path: '/check' },
          { label: `N° ${check.numero}` },
        ]}
        onBack={() => navigate('/check')}
      />

      {/* 1. Datos del cheque */}
      <DetailSection icon={<ReceiptIcon sx={{ fontSize: 20 }} />} title="Datos del Cheque">
        <DetailField label="Número" value={check.numero} />
        <DetailField label="Banco" value={check.banco?.descripcion} />
        <div className="flex flex-col gap-1">
          <span className={detailLabelCls}>Importe</span>
          <span className="text-sm font-semibold text-on-surface">{formatCurrency(check.importe)}</span>
        </div>
        <DetailField label="Endosado" value={check.endosado ? 'Sí' : 'No'} />
        <div className="flex flex-col gap-1">
          <span className={detailLabelCls}>Estado</span>
          <Badge color={stateCfg} label={stateCfg.label} />
        </div>
      </DetailSection>

      {/* 2. Fechas */}
      <DetailSection icon={<CalendarTodayIcon sx={{ fontSize: 20 }} />} title="Fechas" cols={3}>
        <DetailField label="Fecha de emisión" value={formatDate(check.fecha_emision)} />
        <div className="flex flex-col gap-1">
          <span className={detailLabelCls}>Fecha de depósito</span>
          <span className={`text-sm ${isOverdue ? 'text-red-500 font-semibold' : 'text-on-surface'}`}>
            {check.fecha_deposito ? formatDate(check.fecha_deposito) : '—'}
            {isOverdue && <span className="ml-2 text-xs font-normal text-red-400">Vencida</span>}
          </span>
        </div>
        {check.endosado && (
          <DetailField label="Fecha de endoso" value={formatDate(check.fecha_endoso)} />
        )}
      </DetailSection>

      {/* 3. Datos del cliente */}
      {check.cliente && (
        <DetailSection
          icon={<PersonIcon sx={{ fontSize: 20 }} />}
          title="Datos del Cliente"
          tooltip="Cliente que abonó este cheque"
        >
          <DetailField label="CUIT" value={check.cliente.cuit} />
          <DetailField label="Razón Social" value={check.cliente.razon_social} />
          <DetailField label="Fecha de pago" value={formatDate(check.cliente.fecha_pago)} />
        </DetailSection>
      )}

      {/* 4. Pago asociado (si fue endosado) */}
      {check.pago_compra && (
        <DetailSection
          icon={<PaymentsIcon sx={{ fontSize: 20 }} />}
          title="Pago Asociado"
          tooltip="Pago de compra al que se endosó este cheque"
        >
          {/* El número lleva al detalle del pago, como en el detalle de la compra. */}
          <div className="flex flex-col gap-1">
            <span className={detailLabelCls}>Pago</span>
            <button
              type="button"
              onClick={() => navigate(`/purchase-payment/detail/${check.pago_compra.id}`)}
              className="self-start text-sm font-semibold text-accent hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-accent/40 rounded"
            >
              Pago N° {String(check.pago_compra.id).padStart(8, '0')}
            </button>
          </div>
          <DetailField label="Proveedor" value={check.pago_compra.proveedor} />
          <DetailField label="Fecha de pago" value={formatDate(check.pago_compra.fecha_pago)} />
          <div className="flex flex-col gap-1">
            <span className={detailLabelCls}>Importe abonado</span>
            <span className="text-sm font-semibold text-on-surface">{formatCurrency(check.pago_compra.importe_abonado)}</span>
          </div>
        </DetailSection>
      )}

      {/* En mobile Volver va abajo de todo, a lo ancho (en desktop está arriba, en PageHeader). */}
      <div className="sm:hidden pt-6 border-t border-border-subtle">
        <BackButton onClick={() => navigate('/check')} className="w-full px-6 py-2.5 text-sm" />
      </div>

    </div>
  );
};

export default CheckDetail;
