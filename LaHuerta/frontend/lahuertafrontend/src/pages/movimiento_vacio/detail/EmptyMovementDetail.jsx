import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import useMediaQuery from '@mui/material/useMediaQuery';
import { emptyMovementUrl } from '../../../constants/urls';
import { HOME, PROVEEDORES } from '../../../constants/breadcrumbs';
import { MovementTypeBadge } from '../../../constants/grid/MovimientoVacio';
import { formatCurrency } from '../../../utils/currency';
import { formatDate } from '../../../utils/date';
import { useToast } from '../../../context/ToastContext';
import AlertDialog from '../../../components/DialogAlert';
import BusinessIcon from '@mui/icons-material/BusinessOutlined';
import Inventory2Icon from '@mui/icons-material/Inventory2Outlined';
import AccountBalanceWalletOutlinedIcon from '@mui/icons-material/AccountBalanceWalletOutlined';
import BackButton from '../../../components/BackButton';
import DeleteMessage from '../../../components/DeleteMessage';
import PageHeader from '../../../components/PageHeader';
import DeleteButton from '../../../components/DeleteButton';
import EditButton from '../../../components/EditButton';
import DetailSection, { DetailField, detailLabelCls } from '../../../components/DetailSection';


const EmptyMovementDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const isMobile = useMediaQuery('(max-width:600px)');
  const [movement, setMovement] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [confirmOpen, setConfirmOpen] = useState(false);

  const handleDelete = async () => {
    await axios.delete(`${emptyMovementUrl}${id}/`);
    showToast('Movimiento eliminado.');
    navigate('/empty-movement');
  };

  useEffect(() => {
    const fetchMovement = async () => {
      try {
        const response = await axios.get(`${emptyMovementUrl}${id}/`);
        setMovement(response.data);
      } catch (err) {
        console.error('Error cargando movimiento de vacíos:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    if (id) fetchMovement();
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-12 h-12 border-4 border-t-4 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (error || !movement) {
    return (
      <div className="w-full max-w-7xl mx-auto space-y-8 pb-12">
        <p className="text-sm text-red-500">Error al cargar el movimiento de vacíos.</p>
        <BackButton onClick={() => navigate('/empty-movement')} label="Volver al listado" />
      </div>
    );
  }

  const supplierName = movement.proveedor?.nombre || '—';

  return (
    <div className="w-full max-w-7xl mx-auto space-y-8 pb-12">

      <PageHeader
        breadcrumbs={[
          HOME,
          PROVEEDORES,
          { label: 'Vacíos', path: '/empty-movement' },
          { label: supplierName },
        ]}
        onBack={() => navigate('/empty-movement')}
      />

      {/* 1. Datos del movimiento */}
      <DetailSection icon={<BusinessIcon sx={{ fontSize: 20 }} />} title="Datos del movimiento">
        <DetailField label="Proveedor" value={supplierName} />
        <DetailField label="Fecha" value={formatDate(movement.fecha)} />
        <div className="flex flex-col gap-1">
          <span className={detailLabelCls}>Tipo</span>
          <MovementTypeBadge type={movement.tipo} />
        </div>
        <DetailField label="N° de comprobante" value={movement.nro_comprobante} />
        <div className="flex flex-col gap-1">
          <span className={detailLabelCls}>Importe</span>
          <span className="text-sm font-semibold text-on-surface">{formatCurrency(movement.importe)}</span>
        </div>
      </DetailSection>

      {/* 2. Vacíos */}
      <DetailSection icon={<Inventory2Icon sx={{ fontSize: 20 }} />} title="Vacíos" cols={1}>
        <div className="space-y-3">
          {movement.contenedores.map((line) => (
            <div key={line.id} className="flex items-center justify-between py-2 border-b border-border-subtle last:border-0">
              <div>
                <p className="text-sm font-medium text-on-surface">{line.tipo_contenedor?.descripcion}</p>
                <p className="text-xs text-on-surface-muted">
                  {line.cantidad} u. × {formatCurrency(line.precio_unitario)}
                </p>
              </div>
              <p className="text-sm font-semibold text-on-surface">{formatCurrency(line.subtotal)}</p>
            </div>
          ))}
          <div className="flex items-center justify-end gap-4 pt-1">
            <span className="text-on-surface-muted text-sm">TOTAL</span>
            <span className="text-base font-bold text-on-surface">{formatCurrency(movement.importe)}</span>
          </div>
        </div>
      </DetailSection>

      {/* Acciones. En desktop: solo Editar (Volver va arriba; Eliminar está en la columna Acción del
          listado). En mobile el listado no tiene esa columna, así que acá van Eliminar, Editar y Volver. */}
      <div className="flex flex-col-reverse gap-3 pt-6 border-t border-border-subtle sm:flex-row sm:justify-end sm:gap-4">
        <div className="sm:hidden">
          <BackButton onClick={() => navigate('/empty-movement')} className="w-full px-6 py-2.5 text-sm" />
        </div>
        {isMobile && (
          <DeleteButton onClick={() => setConfirmOpen(true)} />
        )}
        <EditButton onClick={() => navigate(`/empty-movement/edit/${id}`)} />
      </div>

      <AlertDialog
        open={confirmOpen}
        title="Eliminar movimiento"
        message={(
          <DeleteMessage
            summary={(
              <>
                Vas a eliminar el movimiento de vacíos de <strong>{formatCurrency(movement.importe)}</strong> de{' '}
                <strong>{supplierName}</strong>. No se puede deshacer.
              </>
            )}
            effects={[{
              icon: <AccountBalanceWalletOutlinedIcon sx={{ fontSize: 16 }} />,
              text: 'Se revierte su efecto en la cuenta corriente del proveedor.',
            }]}
          />
        )}
        confirmLabel="Eliminar movimiento"
        onConfirm={handleDelete}
        onCancel={() => setConfirmOpen(false)}
      />

    </div>
  );
};

export default EmptyMovementDetail;
