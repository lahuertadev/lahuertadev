import React, { useCallback, useRef, useState } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';
import useMediaQuery from '@mui/material/useMediaQuery';
import AddCircleOutlineIcon from '@mui/icons-material/AddCircleOutline';
import WarningAmberIcon from '@mui/icons-material/WarningAmber';
import { buyBulkUrl } from '../../../constants/urls';
import { HOME, PROVEEDORES } from '../../../constants/breadcrumbs';
import { extractErrorMessage } from '../../../utils/errors';
import { getTodayDate } from '../../../utils/date';
import { emitTutorialEvent } from '../../../utils/tutorial';
import { TUTORIAL_EVENTS } from '../../../constants/tutorials';
import { useToast } from '../../../context/ToastContext';
import Toast from '../../../components/Toast';
import CountUp from '../../../components/CountUp';
import BasicDatePicker from '../../../components/DatePicker';
import AlertDialog from '../../../components/DialogAlert';
import BulkBuyRow from './BulkBuyRow';
import BuyPageHeader from '../shared/BuyPageHeader';
import EmptiesNotice from '../shared/EmptiesNotice';
import FormActions from '../../../components/FormActions';
import HelpIcon from '../../../components/HelpIcon';
import RequiredMark from '../../../components/RequiredMark';
import useBuyOptions from '../shared/useBuyOptions';
import useExistingBuySuppliers from '../shared/useExistingBuySuppliers';
import {
  createEmptyBlock,
  validateBlock,
  buildBuyPayload,
  calculateBlockTotals,
  getExistingBuyWarning,
  SIGN_HELP_TEXT,
} from '../shared/buyBlockUtils';

// Nombres legibles para los campos que puede devolver el backend en los errores de cada compra.
const FIELD_LABELS = {
  proveedor: 'Proveedor',
  importe: 'Importe',
  senia: 'Seña',
  items: 'Productos',
  producto: 'Producto',
  tipo_venta: 'Tipo de venta',
  cantidad_producto: 'Cantidad',
  precio_bulto: 'Precio',
  precio_unitario: 'Precio unitario',
  detail: null,
  non_field_errors: null,
};

// Aplana los errores anidados de DRF ({ items: [{}, { precio_bulto: ['...'] }] }) en mensajes de texto.
const flattenErrors = (value, path = []) => {
  if (typeof value === 'string') {
    const prefix = path.filter(Boolean).join(' › ');
    return [prefix ? `${prefix}: ${value}` : value];
  }
  if (Array.isArray(value)) {
    return value.flatMap((entry, index) =>
      entry && typeof entry === 'object' && !Array.isArray(entry)
        ? flattenErrors(entry, [...path, `#${index + 1}`])
        : flattenErrors(entry, path)
    );
  }
  if (value && typeof value === 'object') {
    return Object.entries(value).flatMap(([field, fieldErrors]) =>
      flattenErrors(fieldErrors, [...path, field in FIELD_LABELS ? FIELD_LABELS[field] : field])
    );
  }
  return [];
};

const CompraBulkForm = () => {
  const navigate = useNavigate();
  const options = useBuyOptions();
  const { showToast } = useToast();
  const nextKey = useRef(1);

  // Cada compra se carga con el importe total; el detalle de productos es opcional.
  const createEntry = () => ({ key: nextKey.current++, block: createEmptyBlock(), savedBuy: null, serverErrors: [] });
  // La tabla necesita ancho: en pantallas chicas cada compra es una tarjeta.
  const isWide = useMediaQuery('(min-width:1024px)');

  const [buyDate, setBuyDate] = useState(getTodayDate);
  const [entries, setEntries] = useState(() => [createEntry()]);
  const existingSupplierIds = useExistingBuySuppliers(buyDate);

  const [saving, setSaving] = useState(false);
  const [errors, setErrors] = useState({});
  const [toast, setToast] = useState({ open: false, message: '' });
  const [warnings, setWarnings] = useState([]);
  const [showWarningsDialog, setShowWarningsDialog] = useState(false);
  const [resultMessage, setResultMessage] = useState('');

  const pendingEntries = entries.filter((entry) => !entry.savedBuy);
  const savedCount = entries.length - pendingEntries.length;


  // ── Helpers de bloques ────────────────────────────────────────────
  const updateEntryBlock = useCallback((key, updater) => {
    setEntries((prev) =>
      prev.map((entry) => (entry.key === key ? { ...entry, block: updater(entry.block), serverErrors: [] } : entry))
    );
  }, []);

  const addEntry = () => setEntries((prev) => [...prev, createEntry()]);

  const removeEntry = (key) => setEntries((prev) => prev.filter((entry) => entry.key !== key));

  const getExcludedSupplierIds = (key) =>
    entries
      .filter((entry) => entry.key !== key)
      .map((entry) => entry.block.supplier?.id)
      .filter(Boolean);

  const loadTotal = entries.reduce((sum, entry) => sum + calculateBlockTotals(entry.block).total, 0);

  const renderEntry = (layout) => (entry, position) => (
    <BulkBuyRow
      key={entry.key}
      entry={entry}
      position={position + 1}
      layout={layout}
      onChange={(updater) => updateEntryBlock(entry.key, updater)}
      onRemove={!entry.savedBuy && pendingEntries.length > 1 ? () => removeEntry(entry.key) : undefined}
      options={options}
      errors={errors[entry.key]}
      excludedSupplierIds={getExcludedSupplierIds(entry.key)}
      existingBuyDate={entry.block.supplier && existingSupplierIds.includes(entry.block.supplier.id) ? buyDate : null}
    />
  );

  // ── Validación ─────────────────────────────────────────────────────
  const validate = () => {
    const nextErrors = {};
    if (!buyDate) nextErrors.date = 'Debe ingresar una fecha';

    pendingEntries.forEach((entry) => {
      const blockErrors = validateBlock(entry.block);
      if (Object.keys(blockErrors).length > 0) nextErrors[entry.key] = blockErrors;
    });

    return nextErrors;
  };

  // ── Guardar ────────────────────────────────────────────────────────
  const handleSave = async () => {
    const validationErrors = validate();

    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }

    setErrors({});

    // Advertencias por proveedor: compra ya cargada en la fecha.
    const nextWarnings = pendingEntries
      .map((entry) => {
        const messages = [];
        if (existingSupplierIds.includes(entry.block.supplier.id)) {
          messages.push(getExistingBuyWarning(buyDate));
        }
        return { supplierName: entry.block.supplier.nombre, messages };
      })
      .filter((warning) => warning.messages.length > 0);

    if (nextWarnings.length > 0) {
      setWarnings(nextWarnings);
      setShowWarningsDialog(true);
      return;
    }

    await executeSave();
  };

  const applyResult = (result, sentEntries) => {
    const createdByIndex = Object.fromEntries(result.creadas.map(({ index, compra }) => [index, compra]));
    const errorsByIndex = Object.fromEntries(result.errores.map(({ index, errores }) => [index, flattenErrors(errores)]));
    const sentKeys = sentEntries.map((entry) => entry.key);

    setEntries((prev) =>
      prev.map((entry) => {
        const index = sentKeys.indexOf(entry.key);
        if (index === -1) return entry;
        if (createdByIndex[index]) return { ...entry, savedBuy: createdByIndex[index], serverErrors: [] };
        return { ...entry, serverErrors: errorsByIndex[index] || [] };
      })
    );


    if (result.errores.length === 0) {
      emitTutorialEvent(TUTORIAL_EVENTS.purchaseCreated, { id: result.creadas[0]?.compra.id });
      // Cuenta todas las compras de la carga, incluidas las guardadas en intentos anteriores.
      const totalSaved = entries.length;
      showToast(
        totalSaved === 1
          ? 'La compra se cargó correctamente.'
          : `Las ${totalSaved} compras se cargaron correctamente.`
      );
      navigate('/buy');
      return;
    }

    const savedNow = result.creadas.length;
    setResultMessage(
      savedNow > 0
        ? `Se guardaron ${savedNow} de ${sentEntries.length} compras. Corregí las que fallaron y volvé a confirmar: solo se envían las que faltan.`
        : 'No se guardó ninguna compra. Revisá los errores de cada proveedor y volvé a confirmar.'
    );
  };

  const executeSave = async () => {
    setShowWarningsDialog(false);
    setWarnings([]);
    setResultMessage('');
    setSaving(true);

    const sentEntries = pendingEntries;

    try {
      const payload = {
        fecha: buyDate,
        compras: sentEntries.map((entry) => buildBuyPayload(entry.block)),
      };

      const response = await axios.post(buyBulkUrl, payload);
      applyResult(response.data, sentEntries);
    } catch (error) {
      const data = error?.response?.data;

      // 400 con resultado por compra: ninguna se guardó, pero cada una trae su error.
      if (data?.creadas && data?.errores) {
        applyResult(data, sentEntries);
        return;
      }

      setToast({ open: true, message: extractErrorMessage(error, 'Error al guardar las compras.') });
    } finally {
      setSaving(false);
    }
  };

  // Igual que en la carga simple: Confirmar se habilita cuando todas las compras pendientes están completas.
  const isFormComplete = pendingEntries.length > 0 && Object.keys(validate()).length === 0;

  // ── Render ─────────────────────────────────────────────────────────
  return (
    <div className="container mx-auto py-6 px-4 sm:px-6 bg-surface-card rounded shadow-sm border border-border-subtle w-full max-w-7xl">
      <Toast
        open={toast.open}
        message={toast.message}
        onClose={() => setToast({ open: false, message: '' })}
        responsive
      />

      <BuyPageHeader
        breadcrumbs={[
          { label: HOME.label, path: HOME.path },
          { label: PROVEEDORES.label, path: PROVEEDORES.path },
          { label: 'Compras', path: '/buy' },
          { label: 'Nueva compra', path: '/buy/create' },
          { label: 'Carga masiva' },
        ]}
        title="Carga masiva"
        subtitle="Varias compras a distintos proveedores para una misma fecha: cargá la fecha una vez y agregá una fila por proveedor."
        onBack={() => navigate('/buy/create')}
      />

      {/* Fecha única de la carga */}
      <div className="mb-6 max-w-xs" data-tour="bulk-date">
        <BasicDatePicker
          label={<>Fecha<RequiredMark /></>}
          name="fecha"
          required
          value={buyDate}
          onChange={(date) => setBuyDate(date)}
          hasError={Boolean(errors.date)}
          disabled={savedCount > 0}
        />
        {errors.date && <p className="text-red-500 text-xs mt-1">{errors.date}</p>}
        <p className="text-xs text-on-surface-muted mt-1">
          {savedCount > 0
            ? 'La fecha queda fija porque ya hay compras guardadas en esta carga.'
            : 'Todas las compras de esta carga se registran con esta fecha.'}
        </p>
      </div>

      {resultMessage && (
        <div className="flex items-start gap-2 mb-6 p-3 rounded-lg border border-amber-500/40 bg-amber-500/10 text-sm text-on-surface">
          <WarningAmberIcon sx={{ fontSize: 20, color: '#d97706' }} />
          <span>{resultMessage}</span>
        </div>
      )}

      {/* Una compra por proveedor: fila de la tabla en web, tarjeta en mobile */}
      {isWide ? (
        <table className="w-full border-collapse">
          <thead>
            <tr>
              {[
                ['', 'w-9'],
                ['Proveedor', ''],
                ['Importe', 'w-36'],
                [<span key="sign" className="inline-flex items-center gap-1.5">Seña <HelpIcon text={SIGN_HELP_TEXT} /></span>, 'w-32'],
                ['Total', 'w-36 text-right'],
                ['Cuenta corriente', 'w-64 text-right'],
                ['', 'w-20'],
              ].map(([label, cls], index) => (
                <th
                  key={index}
                  className={`px-2 py-2 border-b border-border-subtle text-left text-[0.6875rem] font-bold uppercase tracking-wider text-on-surface-muted ${cls}`}
                >
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>{entries.map(renderEntry('row'))}</tbody>
        </table>
      ) : (
        <div className="space-y-4">{entries.map(renderEntry('card'))}</div>
      )}

      {/* Pie: agregar proveedor a la izquierda y el total de la carga abajo a la derecha */}
      <div className="flex flex-col gap-3 mt-4 mb-6 sm:flex-row sm:items-start sm:justify-between">
        <button
          type="button"
          onClick={addEntry}
          data-tour="bulk-add"
          className="flex items-center gap-1 self-start pt-1 bg-transparent border-none text-blue-lahuerta text-sm font-medium cursor-pointer hover:underline hover:underline-offset-2 focus:outline-none"
          style={{ background: 'transparent', boxShadow: 'none' }}
        >
          <AddCircleOutlineIcon fontSize="small" /> Agregar proveedor
        </button>

        <div
          className="flex flex-col gap-1 w-full sm:w-[300px] px-4 py-3 md:px-5 rounded-lg border border-border-subtle bg-surface-low/50"
          data-testid="bulk-load-total"
        >
          <span className="text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider">
            Total de la carga · {entries.length} compra{entries.length !== 1 ? 's' : ''}
          </span>
          <CountUp value={loadTotal} className="text-xl font-bold text-on-surface" />
        </div>
      </div>

      <EmptiesNotice className="mb-6" />

      <AlertDialog
        open={showWarningsDialog}
        title="Revisá antes de guardar"
        message={
          <div className="space-y-3">
            {warnings.map((warning) => (
              <div key={warning.supplierName}>
                <p className="font-semibold">{warning.supplierName}</p>
                <ul className="list-disc list-inside space-y-1">
                  {warning.messages.map((message, index) => <li key={index}>{message}</li>)}
                </ul>
              </div>
            ))}
            <p className="text-xs">¿Querés guardar las compras de todas formas?</p>
          </div>
        }
        tone="warning"
        confirmLabel="Guardar igual"
        cancelLabel="Volver a revisar"
        onConfirm={executeSave}
        onCancel={() => setShowWarningsDialog(false)}
      />

      <FormActions
        onCancel={() => navigate('/buy')}
        cancelLabel={savedCount > 0 ? 'Salir' : 'Cancelar'}
        onConfirm={handleSave}
        confirmLabel={saving ? 'Guardando…' : `Confirmar ${pendingEntries.length} compra${pendingEntries.length !== 1 ? 's' : ''}`}
        confirmDisabled={saving || !isFormComplete}
        onBack={() => navigate('/buy/create')}
      />
    </div>
  );
};

export default CompraBulkForm;
