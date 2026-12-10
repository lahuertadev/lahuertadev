import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import useMediaQuery from '@mui/material/useMediaQuery';
import { clientUrl } from '../../../constants/urls';
import { getActiveBadgeStyle } from '../../../constants/statusBadge';
import { formatCuit } from '../../../utils/cuit';
import { formatCurrency } from '../../../utils/currency';
import { formatDate } from '../../../utils/date';
import { extractErrorMessage } from '../../../utils/errors';
import { useToast } from '../../../context/ToastContext';
import AlertDialog from '../../../components/DialogAlert';
import BusinessIcon from '@mui/icons-material/BusinessOutlined';
import LocationOnIcon from '@mui/icons-material/LocationOnOutlined';
import ReceiptLongIcon from '@mui/icons-material/ReceiptLongOutlined';
import AccountBalanceWalletIcon from '@mui/icons-material/AccountBalanceWalletOutlined';
import CalendarTodayIcon from '@mui/icons-material/CalendarTodayOutlined';
import PhoneIcon from '@mui/icons-material/PhoneOutlined';
import VerifiedUserIcon from '@mui/icons-material/VerifiedUserOutlined';
import BackButton from '../../../components/BackButton';
import DeleteButton from '../../../components/DeleteButton';
import EditButton from '../../../components/EditButton';
import ContactList from '../../../components/ContactList';
import DetailSection, { DetailField, detailLabelCls } from '../../../components/DetailSection';


// Subtítulo de un grupo de campos dentro de una sección (ej. Facturación y Entrega en Dirección).
const groupTitleCls = 'md:col-span-3 text-xs font-bold text-accent uppercase tracking-wider';


const ClientDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const isMobile = useMediaQuery('(max-width:600px)');
  const [client, setClient] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const { showToast } = useToast();

  const handleDelete = async () => {
    try {
      await axios.delete(`${clientUrl}${id}/`);
      showToast('El cliente se eliminó correctamente.');
      navigate('/client');
    } catch (err) {
      console.error('Error eliminando cliente:', err);
      setConfirmOpen(false);
      showToast(extractErrorMessage(err, 'No se pudo eliminar el cliente.'), { variant: 'error' });
    }
  };

  useEffect(() => {
    const fetchClient = async () => {
      try {
        const response = await axios.get(`${clientUrl}${id}/`);
        setClient(response.data);
      } catch (err) {
        console.error('Error cargando cliente:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    if (id) fetchClient();
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-12 h-12 border-4 border-t-4 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (error || !client) {
    return (
      <div className="w-full max-w-7xl mx-auto space-y-8 pb-12">
        <p className="text-sm text-red-500">Error al cargar el cliente.</p>
        <BackButton onClick={() => navigate('/client')} label="Volver al listado" />
      </div>
    );
  }

  return (
    <div className="w-full max-w-7xl mx-auto space-y-8 pb-12">

      {/* Breadcrumbs + Volver arriba a la derecha, separados del contenido con la misma línea que el pie */}
      <div className="flex items-center justify-between gap-4 pb-4 border-b border-border-subtle">
        <nav className="flex items-center flex-wrap gap-2 text-sm font-medium text-on-surface-muted">
          <span className="whitespace-nowrap hover:text-accent cursor-pointer transition-colors" onClick={() => navigate('/')}>Inicio</span>
          <span className="text-xs">›</span>
          <span className="whitespace-nowrap hover:text-accent cursor-pointer transition-colors" onClick={() => navigate('/client')}>Clientes</span>
          <span className="text-xs">›</span>
          <span className="text-on-surface font-semibold">{client.razon_social}</span>
        </nav>
        <BackButton onClick={() => navigate('/client')} className="shrink-0 px-5 py-2.5 text-sm" />
      </div>

      {/* 1. Datos de la Empresa */}
      <DetailSection icon={<BusinessIcon sx={{ fontSize: 20 }} />} title="Datos de la Empresa">
        <DetailField label="CUIT" value={formatCuit(client.cuit)} />
        <DetailField label="Razón Social" value={client.razon_social} />
        <DetailField label="Nombre Fantasía" value={client.nombre_fantasia} />
      </DetailSection>

      {/* 2. Dirección: la de facturación y la de entrega */}
      <DetailSection icon={<LocationOnIcon sx={{ fontSize: 20 }} />} title="Dirección">
        <h3 className={groupTitleCls}>Facturación</h3>
        <DetailField label="Provincia" value={client.localidad?.municipio?.provincia?.nombre} />
        <DetailField label="Municipio" value={client.localidad?.municipio?.nombre} />
        <DetailField label="Localidad" value={client.localidad?.nombre} />
        <DetailField label="Dirección" value={client.domicilio} />

        <div className="md:col-span-3 border-t border-border-subtle" />

        <h3 className={groupTitleCls}>Entrega</h3>
        {client.localidad_entrega ? (
          <>
            <DetailField label="Provincia" value={client.localidad_entrega.municipio?.provincia?.nombre} />
            <DetailField label="Municipio" value={client.localidad_entrega.municipio?.nombre} />
            <DetailField label="Localidad" value={client.localidad_entrega.nombre} />
            <DetailField label="Dirección" value={client.domicilio_entrega} />
          </>
        ) : (
          <DetailField label="Dirección" value="Igual a la de facturación" />
        )}
      </DetailSection>

      {/* 3. Facturación */}
      <DetailSection icon={<ReceiptLongIcon sx={{ fontSize: 20 }} />} title="Facturación">
        <DetailField label="Condición IVA" value={client.condicion_IVA?.descripcion} />
        <DetailField label="Lista de Precios" value={client.lista_precios ? client.lista_precios.nombre : 'Precio manual'} />
      </DetailSection>

      {/* 4. Cuenta Corriente */}
      <DetailSection icon={<AccountBalanceWalletIcon sx={{ fontSize: 20 }} />} title="Cuenta Corriente" cols={2}>
        <div className="flex flex-col gap-1">
          <span className={detailLabelCls}>Saldo</span>
          <span className={`text-sm font-semibold ${parseFloat(client.cuenta_corriente) < 0 ? 'text-green-600' : parseFloat(client.cuenta_corriente) > 0 ? 'text-red-500' : 'text-on-surface'}`}>
            {formatCurrency(client.cuenta_corriente)}
          </span>
          <p className="mt-1 text-xs text-on-surface-muted">Positivo: el cliente tiene deuda. Negativo: el cliente tiene saldo a favor.</p>
        </div>
      </DetailSection>

      {/* 5. Fecha de Inicio de Ventas */}
      <DetailSection icon={<CalendarTodayIcon sx={{ fontSize: 20 }} />} title="Fecha de inicio de ventas" cols={2}>
        <DetailField label="Fecha de inicio" value={formatDate(client.fecha_inicio_ventas)} />
      </DetailSection>

      {/* 6. Contacto */}
      <DetailSection icon={<PhoneIcon sx={{ fontSize: 20 }} />} title="Contacto">
        <ContactList contacts={client.contactos} />
      </DetailSection>

      {/* 7. Estado */}
      <DetailSection icon={<VerifiedUserIcon sx={{ fontSize: 20 }} />} title="Estado" cols={2}>
        <div className="flex flex-col gap-1">
          <span className={detailLabelCls}>Estado del cliente</span>
          <span style={{ ...getActiveBadgeStyle(client.estado), display: 'inline-flex', width: 'fit-content' }}>
            {client.estado ? 'Activo' : 'Inactivo'}
          </span>
        </div>
      </DetailSection>

      {/* Acciones: mismo layout que FormActions (abajo a la derecha; en mobile apiladas a lo ancho, la principal arriba).
          En desktop se elimina desde el listado; en mobile no hay acciones en la grilla, por eso Eliminar va acá. */}
      <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-3 sm:gap-4 pt-4 border-t border-border-subtle">
        {isMobile && (
          <DeleteButton onClick={() => setConfirmOpen(true)} />
        )}
        <EditButton onClick={() => navigate(`/client/edit/${id}`)} label="Editar cliente" />
      </div>

      <AlertDialog
        open={confirmOpen}
        title="Eliminar cliente"
        message={`¿Estás seguro que querés eliminar a ${client?.razon_social}? Esta acción no se puede deshacer.`}
        onConfirm={handleDelete}
        onCancel={() => setConfirmOpen(false)}
      />

    </div>
  );
};

export default ClientDetail;
