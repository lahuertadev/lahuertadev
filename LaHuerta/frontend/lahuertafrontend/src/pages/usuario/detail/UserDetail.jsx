import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import Avatar from '@mui/material/Avatar';
import useMediaQuery from '@mui/material/useMediaQuery';
import { authUsersUrl } from '../../../constants/urls';
import { HOME } from '../../../constants/breadcrumbs';
import { formatDate, formatDateTime, formatRelativeTime } from '../../../utils/date';
import { extractErrorMessage } from '../../../utils/errors';
import { useAuth } from '../../../context/AuthContext';
import { useToast } from '../../../context/ToastContext';
import BadgeIcon from '@mui/icons-material/BadgeOutlined';
import PersonIcon from '@mui/icons-material/PersonOutline';
import DetailSection, { DetailField, detailLabelCls } from '../../../components/DetailSection';
import PageHeader from '../../../components/PageHeader';
import BackButton from '../../../components/BackButton';
import { RoleSelect, StatusSelect } from '../shared/UserSelects';

const LabeledValue = ({ label, children }) => (
  <div className="flex flex-col gap-1">
    <span className={detailLabelCls}>{label}</span>
    <div>{children}</div>
  </div>
);

const lastLoginText = (lastLogin) => {
  if (!lastLogin) return 'Nunca';
  return `${formatRelativeTime(lastLogin)} (${formatDateTime(lastLogin)})`;
};

const UserDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user: currentUser } = useAuth();
  const { showToast } = useToast();
  const isMobile = useMediaQuery('(max-width:600px)');
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const fetchUser = async () => {
      try {
        const response = await axios.get(`${authUsersUrl}${id}/`);
        setUser(response.data);
      } catch (err) {
        console.error('Error cargando usuario:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    if (id) fetchUser();
  }, [id]);

  // Los mismos PATCH que la grilla. La respuesta trae el rol y el estado actualizados.
  const updateUser = async (path, body, fallbackError) => {
    setBusy(true);
    try {
      const response = await axios.patch(`${authUsersUrl}${id}/${path}/`, body);
      const { role, is_active: isActive, approved_at: approvedAt } = response.data;
      setUser((prev) => ({ ...prev, role, is_active: isActive, approved_at: approvedAt }));
    } catch (err) {
      showToast(extractErrorMessage(err, fallbackError), { variant: 'error' });
    } finally {
      setBusy(false);
    }
  };

  const goBack = () => navigate('/user');

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-12 h-12 border-4 border-t-4 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (error || !user) {
    return (
      <div className="w-full max-w-5xl mx-auto space-y-8 pb-12">
        <p className="text-sm text-red-500">Error al cargar el usuario.</p>
        <BackButton onClick={goBack} label="Volver al listado" />
      </div>
    );
  }

  const displayName = `${user.first_name || ''} ${user.last_name || ''}`.trim() || user.username;
  // En desktop el rol y el estado se cambian en la grilla; en mobile la grilla no muestra el rol, así que
  // se cambian acá. El propio Socio y otro Socio no se pueden cambiar (igual que en la grilla).
  const isLockedUser = user.id === currentUser?.id || user.role === 'superuser';
  const canManage = isMobile && !isLockedUser;

  return (
    <div className="w-full max-w-5xl mx-auto space-y-8 pb-12">

      <PageHeader
        breadcrumbs={[HOME, { label: 'Usuarios', path: '/user' }, { label: displayName }]}
        onBack={goBack}
      />

      {/* 1. Datos de la cuenta */}
      <DetailSection icon={<BadgeIcon sx={{ fontSize: 20 }} />} title="Datos de la Cuenta" cols={2}>
        <DetailField label="Email" value={user.email} />
        <DetailField label="Nombre de usuario" value={user.username} />
        <LabeledValue label="Rol">
          <RoleSelect
            role={user.role}
            busy={busy}
            readOnly={!canManage}
            onChange={(role) => updateUser('role', { role }, 'Error al cambiar el rol del usuario.')}
          />
        </LabeledValue>
        <LabeledValue label="Estado">
          <StatusSelect
            isActive={user.is_active}
            isPending={!user.is_active && !user.approved_at}
            busy={busy}
            readOnly={!canManage}
            onChange={(isActive) => updateUser('status', { is_active: isActive }, 'Error al cambiar el estado del usuario.')}
          />
        </LabeledValue>
        <DetailField label="Miembro desde" value={user.date_joined ? formatDate(user.date_joined) : ''} />
        <DetailField label="Última conexión" value={lastLoginText(user.last_login)} />
      </DetailSection>

      {/* 2. Datos personales */}
      <DetailSection icon={<PersonIcon sx={{ fontSize: 20 }} />} title="Datos Personales" cols={2}>
        <div className="flex items-center gap-6 md:col-span-2">
          <Avatar src={user.avatar || undefined} sx={{ width: 96, height: 96, fontSize: '2rem', bgcolor: '#4a7bc4' }}>
            {(user.first_name?.[0] || user.username?.[0] || '?').toUpperCase()}
          </Avatar>
        </div>
        <DetailField label="Nombre" value={user.first_name} />
        <DetailField label="Apellido" value={user.last_name} />
        <DetailField label="Fecha de nacimiento" value={user.birth_date ? formatDate(user.birth_date) : ''} />
        <DetailField label="Teléfono" value={user.phone} />
        <div className="md:col-span-2">
          <DetailField label="Domicilio" value={user.address} />
        </div>
      </DetailSection>

      {/* En mobile Volver va abajo, a lo ancho (en desktop está arriba, en el PageHeader). */}
      <div className="sm:hidden pt-6 border-t border-border-subtle">
        <BackButton onClick={goBack} className="w-full px-6 py-2.5 text-sm" />
      </div>

    </div>
  );
};

export default UserDetail;
