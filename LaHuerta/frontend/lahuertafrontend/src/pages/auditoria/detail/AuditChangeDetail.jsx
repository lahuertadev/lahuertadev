import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import axios from 'axios';
import ManageSearchOutlinedIcon from '@mui/icons-material/ManageSearchOutlined';
import CompareArrowsOutlinedIcon from '@mui/icons-material/CompareArrowsOutlined';
import HistoryOutlinedIcon from '@mui/icons-material/HistoryOutlined';
import OpenInNewOutlinedIcon from '@mui/icons-material/OpenInNewOutlined';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import { auditUrl } from '../../../constants/urls';
import { HOME } from '../../../constants/breadcrumbs';
import { AUDIT_SECTIONS, auditChangeTone, auditRecordDetailPath } from '../../../constants/audit';
import { formatDateTime } from '../../../utils/date';
import BackButton from '../../../components/BackButton';
import PageHeader from '../../../components/PageHeader';
import SpotlightButton from '../../../components/SpotlightButton';
import StatusBadge from '../../../components/StatusBadge';
import DetailSection, { DetailField, detailLabelCls } from '../../../components/DetailSection';

const AUDIT_LIST_PATH = '/audit';

// Texto de un cambio sin campos: un alta, una baja, un guardado que no cambió nada, o el primer cambio
// de un registro cargado antes de la auditoría (no hay una versión anterior con qué compararlo).
const NO_FIELDS_TEXT = {
  created: 'Se cargó el registro. En un alta no hay valores anteriores.',
  deleted: 'Se borró el registro.',
  unchanged: 'Se guardó el registro sin cambios en sus campos.',
  firstRecorded: 'El registro se cargó antes de que existiera la auditoría y este es su primer cambio registrado: '
    + 'no hay una versión anterior para saber qué valores cambiaron. Los cambios siguientes sí lo muestran.',
};

const noFieldsText = (change, isUnchangedSave) => {
  if (isUnchangedSave) return NO_FIELDS_TEXT.unchanged;
  if (change.first_recorded) return NO_FIELDS_TEXT.firstRecorded;
  return NO_FIELDS_TEXT[change.type] || NO_FIELDS_TEXT.unchanged;
};

/**
 * Detalle de un cambio de la auditoría (DEV-156): quién lo hizo, cuándo, qué campos cambiaron (valor
 * anterior y nuevo) y el resto del historial del registro. La ruta trae la entidad, el registro y el
 * cambio (/audit/detail/<entidad>/<registro>/<cambio>); los datos salen del historial del registro.
 * Un guardado sin cambios no está en ese historial: se muestra con la fila del listado (state).
 */
const AuditChangeDetail = () => {
  const { entity, recordId, changeId } = useParams();
  const navigate = useNavigate();
  const { state } = useLocation();
  const listRow = state?.item;
  const [trail, setTrail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchTrail = async () => {
      setLoading(true);
      try {
        const response = await axios.get(`${auditUrl}${entity}/${recordId}/`);
        setTrail(response.data);
      } catch (err) {
        console.error('Error cargando la auditoría:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchTrail();
  }, [entity, recordId]);

  const goToList = () => navigate(AUDIT_LIST_PATH);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-12 h-12 border-4 border-t-4 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  const change = trail?.changes.find((c) => String(c.id) === changeId);
  // Un guardado sin cambios no está en el historial del registro: se muestra con la fila del listado.
  const unchangedSave = !change && listRow ? {
    date: null, dateText: listRow.date, user: listRow.user, type: listRow.type, type_label: listRow.typeLabel, fields: [],
  } : null;
  const shown = change || unchangedSave;

  if (error || !trail || !shown) {
    return (
      <div className="w-full max-w-7xl mx-auto space-y-8 pb-12">
        <p className="text-sm text-red-500">{error ? 'Error al cargar el cambio.' : 'No se encontró el cambio.'}</p>
        <BackButton onClick={goToList} label="Volver al listado" />
      </div>
    );
  }

  const section = trail.entity_label || AUDIT_SECTIONS.find((s) => s.value === entity)?.name;
  const recordName = trail.record_label || listRow?.record || `N.º ${recordId}`;
  const isDeleted = trail.changes.some((c) => c.type === 'deleted');
  const recordPath = isDeleted ? null : auditRecordDetailPath(entity, recordId);
  const otherChanges = trail.changes.filter((c) => c !== change);

  return (
    <div className="w-full max-w-7xl mx-auto space-y-8 pb-12">

      <PageHeader
        breadcrumbs={[HOME, { label: 'Auditoría', path: AUDIT_LIST_PATH }, { label: recordName }]}
        onBack={goToList}
      />

      {/* 1. El cambio */}
      <DetailSection icon={<ManageSearchOutlinedIcon sx={{ fontSize: 20 }} />} title="Cambio">
        <div className="flex flex-col gap-1">
          <span className={detailLabelCls}>Tipo</span>
          <span><StatusBadge tone={auditChangeTone(shown.type)} label={shown.type_label} /></span>
        </div>
        <DetailField label="Usuario" value={shown.user || 'Sin usuario'} />
        <DetailField label="Fecha y hora" value={shown.date ? formatDateTime(shown.date) : shown.dateText} />
        <DetailField label="Sección" value={section} />
        <DetailField label="Registro" value={recordName} />
        {shown.reason && <DetailField label="Motivo" value={shown.reason} />}
      </DetailSection>

      {/* 2. Qué cambió */}
      <DetailSection icon={<CompareArrowsOutlinedIcon sx={{ fontSize: 20 }} />} title="Qué cambió" cols={1}>
        {shown.fields.length === 0 ? (
          <p className="text-sm text-on-surface-muted">{noFieldsText(shown, Boolean(unchangedSave))}</p>
        ) : (
          <ul className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-5">
            {shown.fields.map((field) => (
              <li key={field.field} className="min-w-0">
                <span className={detailLabelCls}>{field.label}</span>
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  <span className="rounded-md bg-surface-low px-2.5 py-1 text-on-surface-muted line-through decoration-on-surface-muted/60">
                    <span className="sr-only">Antes: </span>{field.old ?? '—'}
                  </span>
                  <ArrowForwardIcon aria-hidden="true" sx={{ fontSize: 16 }} className="text-on-surface-muted" />
                  <span className="rounded-md bg-accent/10 px-2.5 py-1 font-semibold text-on-surface">
                    <span className="sr-only">Después: </span>{field.new ?? '—'}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </DetailSection>

      {/* 3. El resto del historial del registro */}
      {otherChanges.length > 0 && (
        <DetailSection icon={<HistoryOutlinedIcon sx={{ fontSize: 20 }} />} title="Otros cambios del registro" cols={1}>
          <ul className="divide-y divide-border-subtle">
            {otherChanges.map((other) => (
              <li key={other.id}>
                <button
                  type="button"
                  onClick={() => navigate(`/audit/detail/${entity}/${recordId}/${other.id}`)}
                  className="w-full flex flex-wrap items-center gap-x-3 gap-y-1 py-3 text-left text-sm rounded-lg hover:bg-surface-low focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent"
                >
                  <StatusBadge tone={auditChangeTone(other.type)} label={other.type_label} />
                  <span className="font-medium text-on-surface">{other.user || 'Sin usuario'}</span>
                  <span className="text-on-surface-muted">{formatDateTime(other.date)}</span>
                  {other.fields.length > 0 && (
                    <span className="text-on-surface-muted">
                      · {other.fields.map((f) => f.label).join(', ')}
                    </span>
                  )}
                </button>
              </li>
            ))}
          </ul>
        </DetailSection>
      )}

      {/* Acciones: Ver registro (si no se borró) y, en mobile, Volver abajo de todo. */}
      <div className="flex flex-col-reverse gap-3 pt-6 border-t border-border-subtle sm:flex-row sm:justify-end sm:gap-4">
        <div className="sm:hidden">
          <BackButton onClick={goToList} className="w-full px-6 py-2.5 text-sm" />
        </div>
        {recordPath && (
          <SpotlightButton variant="soft" onClick={() => navigate(recordPath)} className="w-full sm:w-auto px-6 py-2.5 text-sm">
            <OpenInNewOutlinedIcon sx={{ fontSize: 18 }} />
            Ver registro
          </SpotlightButton>
        )}
      </div>
    </div>
  );
};

export default AuditChangeDetail;
