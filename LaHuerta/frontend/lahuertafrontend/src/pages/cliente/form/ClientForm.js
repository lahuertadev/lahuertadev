import React, { useEffect, useState } from 'react';
import { Formik, Form } from 'formik';
import * as Yup from 'yup';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { loadOptions } from '../../../utils/selectOptions';
import { extractErrorMessage } from '../../../utils/errors';
import { clientUrl, ConditionIvaTypeUrl, priceListUrl } from '../../../constants/urls';
import { useToast } from '../../../context/ToastContext';
import BasicDatePicker from '../../../components/DatePicker';
import BusinessIcon from '@mui/icons-material/BusinessOutlined';
import LocationOnIcon from '@mui/icons-material/LocationOnOutlined';
import ReceiptLongIcon from '@mui/icons-material/ReceiptLongOutlined';
import CalendarTodayIcon from '@mui/icons-material/CalendarTodayOutlined';
import PhoneIcon from '@mui/icons-material/PhoneOutlined';
import VerifiedUserIcon from '@mui/icons-material/VerifiedUserOutlined';
import AccountBalanceWalletIcon from '@mui/icons-material/AccountBalanceWalletOutlined';
import AmountInput from '../../../components/AmountInput';
import Tooltip from '@mui/material/Tooltip';
import HelpOutlineIcon from '@mui/icons-material/HelpOutline';
import FormActions from '../../../components/FormActions';
import PageHeader from '../../../components/PageHeader';
import Switch from '../../../components/Switch';
import RequiredMark from '../../../components/RequiredMark';
import ContactFields, { EMPTY_CONTACT, contactsSchema, toContactRows, toContactsPayload } from '../../../components/ContactFields';
import AddressField, { GoogleMapsProvider, addressSchema } from '../../../components/AddressField';
import { EMPTY_ADDRESS, toAddressForm, toAddressPayload } from '../../../utils/address';
import { TUTORIAL_EVENTS } from '../../../constants/tutorials';
import { emitTutorialEvent } from '../../../utils/tutorial';

// ── Utilidades ───────────────────────────────────────────────────────────────

const formatCuit = (raw = '') => {
  const digits = raw.replace(/\D/g, '').slice(0, 11);
  if (digits.length <= 2) return digits;
  if (digits.length <= 10) return `${digits.slice(0, 2)}-${digits.slice(2)}`;
  return `${digits.slice(0, 2)}-${digits.slice(2, 10)}-${digits.slice(10)}`;
};

const BACKEND_TO_FORM_FIELD = {
  cuit: 'cuit',
  razon_social: 'businessName',
  cuenta_corriente: 'checkingAccount',
  nombre_fantasia: 'fantasyName',
  direccion: 'billingAddress',
  direccion_entrega: 'deliveryAddress',
};

// Primer mensaje de error de un campo (las direcciones traen sus errores por campo).
const firstMessage = (value) => {
  if (typeof value === 'string') return value;
  if (Array.isArray(value)) return firstMessage(value[0]);
  if (value && typeof value === 'object') return firstMessage(Object.values(value)[0]);
  return null;
};

const extractFieldErrors = (error) => {
  const data = error?.response?.data;
  if (!data || typeof data !== 'object') return {};
  const result = {};
  for (const [key, value] of Object.entries(data)) {
    if (key === 'detail' || key === 'error') continue;
    const formField = BACKEND_TO_FORM_FIELD[key];
    const message = formField && firstMessage(value);
    if (message) result[formField] = message;
  }
  return result;
};

// ── Estilos reutilizables ─────────────────────────────────────────────────────
const inputCls = (hasError, isLocked = false) =>
  isLocked
    ? 'w-full bg-field-locked px-3 py-2.5 rounded-lg border border-field-locked-border text-sm text-on-surface-muted cursor-not-allowed'
    : `w-full bg-surface-low px-3 py-2.5 rounded-lg border text-sm text-on-surface placeholder:text-gray-400 focus:outline-none focus:ring-2 transition-all ${
        hasError
          ? 'border-red-400 ring-2 ring-red-100'
          : 'border-border-subtle focus:border-blue-lahuerta/40 focus:ring-blue-lahuerta/10'
      }`;

const labelCls = 'block text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider mb-1.5';

// Subtítulo de un grupo de campos dentro de una sección (ej. Facturación y Entrega en Dirección).
const groupTitleCls = 'md:col-span-3 text-xs font-bold text-accent uppercase tracking-wider';

const SectionCard = ({ icon, title, children, cols = 3 }) => (
  <section className="space-y-3">
    <div className="flex items-center gap-2 px-1">
      <span className="text-blue-lahuerta">{icon}</span>
      <h2 className="text-base font-semibold text-on-surface">{title}</h2>
    </div>
    <div className={`bg-surface-card p-6 rounded-xl shadow-sm border border-border-subtle grid grid-cols-1 md:grid-cols-${cols} gap-6`}>
      {children}
    </div>
  </section>
);

const FieldError = ({ error, touched }) =>
  touched && error ? <p className="mt-1 text-xs text-red-500">{error}</p> : null;

const HelpTooltip = ({ text }) => (
  <Tooltip title={text} placement="top" arrow>
    <HelpOutlineIcon sx={{ fontSize: 15, color: '#9ca3af', cursor: 'help', '&:hover': { color: '#4a7bc4' } }} />
  </Tooltip>
);

const PRICE_LIST_HELP = (
  <ul className="list-disc pl-4 space-y-1">
    <li><strong>Sí:</strong> el precio se toma de la lista asignada.</li>
    <li><strong>No:</strong> el precio se ingresa a mano al facturar.</li>
  </ul>
);

const STATE_HELP = (
  <ul className="list-disc pl-4 space-y-1">
    <li><strong>Activo:</strong> el cliente sigue operando.</li>
    <li><strong>Inactivo:</strong> conserva su historial, pero no aparece al asignar listas de precios.</li>
  </ul>
);

// ── Componente principal ──────────────────────────────────────────────────────
const ClientForm = () => {
  const [selectOptions, setSelectOptions] = useState({
    ivaCondition: [],
    priceLists: [],
  });

  const [initialValues, setInitialValues] = useState({
    cuit: '',
    businessName: '',
    fantasyName: '',
    billingAddress: { ...EMPTY_ADDRESS },
    hasDeliveryAddress: false,
    deliveryAddress: { ...EMPTY_ADDRESS },
    ivaCondition: null,
    usesPriceList: true,
    priceList: null,
    contacts: [{ ...EMPTY_CONTACT }],
    salesStartDate: null,
    state: true,
    checkingAccount: '',
  });

  const { id } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const loadInitialOptions = async () => {
    const ivaCondition = await loadOptions(ConditionIvaTypeUrl, (data) =>
      data.map((item) => ({ name: item.descripcion, value: item.id }))
    );
    const priceLists = await loadOptions(priceListUrl, (data) =>
      data.map((item) => ({ name: item.nombre, value: item.id }))
    );
    setSelectOptions({ ivaCondition, priceLists });
  };

  const fetchItemToEdit = async () => {
    try {
      const response = await axios.get(`${clientUrl}${id}/`);
      const data = response.data;
      setInitialValues({
        cuit: data.cuit,
        businessName: data.razon_social,
        fantasyName: data.nombre_fantasia,
        billingAddress: toAddressForm(data.direccion),
        hasDeliveryAddress: Boolean(data.direccion_entrega),
        deliveryAddress: toAddressForm(data.direccion_entrega),
        ivaCondition: { name: data.condicion_IVA.descripcion, value: data.condicion_IVA.id },
        usesPriceList: data.lista_precios != null,
        priceList: data.lista_precios ? { name: data.lista_precios.nombre, value: data.lista_precios.id } : null,
        contacts: toContactRows(data.contactos),
        salesStartDate: data.fecha_inicio_ventas,
        state: data.estado,
        checkingAccount: data.cuenta_corriente,
      });
    } catch (error) {
      console.error('Error al cargar el cliente para edición:', error);
    }
  };

  const validationSchema = Yup.object({
    cuit: Yup.string().required('CUIT es obligatorio'),
    businessName: Yup.string().required('Razón Social es obligatoria'),
    billingAddress: addressSchema,
    // La de entrega se valida solo si se entrega en otra dirección.
    deliveryAddress: Yup.mixed().when('hasDeliveryAddress', {
      is: true,
      then: () => addressSchema,
    }),
    ivaCondition: Yup.object().nullable().required('La Condición de IVA es obligatoria'),
    priceList: Yup.object().nullable().when('usesPriceList', {
      is: true,
      then: (schema) => schema.required('La lista de precios es obligatoria'),
    }),
    salesStartDate: Yup.string().nullable().required('Fecha de inicio de ventas es obligatoria'),
    contacts: contactsSchema,
  });

  const mapFormDataToBackend = (values) => ({
    cuit: values.cuit,
    razon_social: values.businessName,
    direccion: toAddressPayload(values.billingAddress),
    direccion_entrega: values.hasDeliveryAddress ? toAddressPayload(values.deliveryAddress) : null,
    condicion_IVA: values.ivaCondition?.value,
    lista_precios: values.usesPriceList ? values.priceList?.value : null,
    contactos: toContactsPayload(values.contacts),
    fecha_inicio_ventas: values.salesStartDate,
    nombre_fantasia: values.fantasyName,
    estado: values.state,
    cuenta_corriente: values.checkingAccount !== '' ? values.checkingAccount : '0',
  });

  const handleSubmit = async (values, { setFieldError, setFieldTouched }) => {
    try {
      const mappedValues = mapFormDataToBackend(values);
      if (id) {
        await axios.put(`${clientUrl}${id}/`, mappedValues);
      } else {
        const response = await axios.post(clientUrl, mappedValues);
        emitTutorialEvent(TUTORIAL_EVENTS.clientCreated, { id: response.data.id });
      }
      showToast(id ? 'El cliente se actualizó correctamente.' : 'El cliente se creó correctamente.');
      navigate('/client');
    } catch (error) {
      console.error('Error enviando el formulario:', error);
      const fieldErrors = extractFieldErrors(error);
      Object.entries(fieldErrors).forEach(([field, message]) => {
        setFieldError(field, message);
        setFieldTouched(field, true, false);
      });
      showToast(extractErrorMessage(error), { variant: 'error' });
    }
  };

  useEffect(() => {
    const load = async () => {
      await loadInitialOptions();
      if (id) await fetchItemToEdit();
    };
    load();
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <GoogleMapsProvider>
    <Formik
      initialValues={initialValues}
      validationSchema={validationSchema}
      enableReinitialize
      onSubmit={handleSubmit}
    >
      {(formik) => {
        const { values, errors, touched, handleChange, setFieldValue, setFieldTouched, setValues, setTouched, isSubmitting } = formik;
        return (
          <Form className="w-full max-w-7xl mx-auto space-y-8 pb-12">

            <PageHeader
              breadcrumbs={[
                { label: 'Inicio', path: '/' },
                { label: 'Clientes', path: '/client' },
                { label: id ? 'Editar Cliente' : 'Nuevo Cliente' },
              ]}
              onBack={() => navigate('/client')}
            />

            {/* 1. Datos de la Empresa */}
            <SectionCard icon={<BusinessIcon sx={{ fontSize: 20 }} />} title="Datos de la Empresa">
              <div className="flex flex-col gap-1" data-tour="client-cuit">
                <label className={labelCls}>CUIT<RequiredMark /></label>
                <input
                  name="cuit"
                  value={formatCuit(values.cuit)}
                  onChange={(e) => {
                    const raw = e.target.value.replace(/\D/g, '').slice(0, 11);
                    setFieldValue('cuit', raw);
                  }}
                  placeholder="20-XXXXXXXX-X"
                  aria-required="true"
                  className={inputCls(touched.cuit && errors.cuit)}
                />
                <FieldError error={errors.cuit} touched={touched.cuit} />
              </div>
              <div className="flex flex-col gap-1" data-tour="client-business-name">
                <label className={labelCls}>Razón Social<RequiredMark /></label>
                <input
                  name="businessName"
                  value={values.businessName}
                  onChange={handleChange}
                  placeholder="Nombre legal de la empresa"
                  aria-required="true"
                  className={inputCls(touched.businessName && errors.businessName)}
                />
                <FieldError error={errors.businessName} touched={touched.businessName} />
              </div>
              <div className="flex flex-col gap-1">
                <label className={labelCls}>Nombre Fantasía</label>
                <input
                  name="fantasyName"
                  value={values.fantasyName}
                  onChange={handleChange}
                  placeholder="Nombre comercial"
                  className={inputCls(false)}
                />
              </div>
            </SectionCard>

            {/* 2. Dirección: la de facturación y, si es otra, la de entrega (buscador de Google) */}
            <SectionCard icon={<LocationOnIcon sx={{ fontSize: 20 }} />} title="Dirección">
              <h3 className={groupTitleCls}>Facturación</h3>
              <AddressField
                value={values.billingAddress}
                onChange={(address) => setFieldValue('billingAddress', address)}
                onBlur={() => setFieldTouched('billingAddress', true)}
                error={errors.billingAddress}
                touched={touched.billingAddress}
                tourId="client-address"
              />

              <div className="md:col-span-3 border-t border-border-subtle" />

              <div className="flex flex-col gap-1" data-tour="client-delivery-toggle">
                <label className={labelCls}>¿Se entrega en otra dirección?</label>
                <div className="flex items-center justify-between h-11 bg-surface-low/50 px-4 rounded-lg">
                  <span className="text-sm font-medium text-on-surface-muted">{values.hasDeliveryAddress ? 'Sí' : 'No'}</span>
                  <Switch
                    checked={values.hasDeliveryAddress}
                    ariaLabel="¿Se entrega en otra dirección?"
                    onChange={(checked) => {
                      setValues(prev => ({ ...prev, hasDeliveryAddress: checked, deliveryAddress: { ...EMPTY_ADDRESS } }));
                      setTouched(prev => ({ ...prev, deliveryAddress: false }), false);
                    }}
                  />
                </div>
              </div>
              {values.hasDeliveryAddress && (
                <>
                  <h3 className={groupTitleCls}>Entrega</h3>
                  <AddressField
                    label="Dirección de entrega"
                    value={values.deliveryAddress}
                    onChange={(address) => setFieldValue('deliveryAddress', address)}
                    onBlur={() => setFieldTouched('deliveryAddress', true)}
                    error={errors.deliveryAddress}
                    touched={touched.deliveryAddress}
                    tourId="client-delivery-address"
                  />
                </>
              )}
            </SectionCard>

            {/* 3. Datos de Facturación */}
            <SectionCard icon={<ReceiptLongIcon sx={{ fontSize: 20 }} />} title="Datos de Facturación">
              <div className="flex flex-col gap-1" data-tour="client-iva-condition">
                <label className={labelCls}>Condición de IVA<RequiredMark /></label>
                <select
                  value={values.ivaCondition?.value || ''}
                  onChange={(e) => {
                    const selected = selectOptions.ivaCondition.find(o => String(o.value) === e.target.value) || null;
                    setFieldValue('ivaCondition', selected);
                  }}
                  aria-required="true"
                  className={inputCls(touched.ivaCondition && errors.ivaCondition)}
                >
                  <option value="">Seleccionar...</option>
                  {selectOptions.ivaCondition.map(opt => (
                    <option key={opt.value} value={opt.value}>{opt.name}</option>
                  ))}
                </select>
                <FieldError error={errors.ivaCondition} touched={touched.ivaCondition} />
              </div>
              <div className="flex flex-col gap-1" data-tour="client-price-list">
                <div className="flex items-center gap-1.5 mb-1.5">
                  <label className={`${labelCls} !mb-0`}>¿Se le factura con lista de precios?</label>
                  <HelpTooltip text={PRICE_LIST_HELP} />
                </div>
                <div className="flex items-center justify-between h-11 bg-surface-low/50 px-4 rounded-lg">
                  <span className="text-sm font-medium text-on-surface-muted">{values.usesPriceList ? 'Sí' : 'No'}</span>
                  <Switch
                    checked={values.usesPriceList}
                    ariaLabel="¿Se le factura con lista de precios?"
                    onChange={(checked) => {
                      setFieldValue('usesPriceList', checked);
                      if (!checked) {
                        setFieldValue('priceList', null);
                        setFieldTouched('priceList', false, false);
                      }
                    }}
                  />
                </div>
              </div>
              {values.usesPriceList && (
                <div className="flex flex-col gap-1" data-tour="client-price-list-select">
                  <label className={labelCls}>Lista de Precios<RequiredMark /></label>
                  <select
                    value={values.priceList?.value || ''}
                    onChange={(e) => {
                      const selected = selectOptions.priceLists.find(o => String(o.value) === e.target.value) || null;
                      setFieldValue('priceList', selected);
                    }}
                    aria-required="true"
                    className={inputCls(touched.priceList && errors.priceList)}
                  >
                    <option value="">Seleccionar...</option>
                    {selectOptions.priceLists.map(opt => (
                      <option key={opt.value} value={opt.value}>{opt.name}</option>
                    ))}
                  </select>
                  <FieldError error={errors.priceList} touched={touched.priceList} />
                </div>
              )}
            </SectionCard>

            {/* 4. Saldo de cuenta corriente */}
            <SectionCard icon={<AccountBalanceWalletIcon sx={{ fontSize: 20 }} />} title="Cuenta Corriente">
              <div className="flex flex-col gap-1">
                <label className={labelCls}>Saldo inicial</label>
                <AmountInput
                  name="checkingAccount"
                  value={values.checkingAccount}
                  onChange={(raw) => setFieldValue('checkingAccount', raw)}
                  hasError={touched.checkingAccount && Boolean(errors.checkingAccount)}
                  allowNegative
                />
                <p className="mt-1 text-xs text-on-surface-muted">Positivo: el cliente tiene deuda. Negativo: el cliente tiene saldo a favor.</p>
              </div>
            </SectionCard>

            {/* 5. Fecha de Inicio de Ventas */}
            <SectionCard icon={<CalendarTodayIcon sx={{ fontSize: 20 }} />} title="Fecha de inicio de ventas">
              <div className="flex flex-col gap-1" data-tour="client-sales-start">
                <label className={labelCls}>Fecha de inicio<RequiredMark /></label>
                <BasicDatePicker
                  value={values.salesStartDate}
                  onChange={(date) => setFieldValue('salesStartDate', date)}
                  hasError={touched.salesStartDate && Boolean(errors.salesStartDate)}
                  required
                />
                <FieldError error={errors.salesStartDate} touched={touched.salesStartDate} />
              </div>
            </SectionCard>

            {/* 6. Contacto */}
            <SectionCard icon={<PhoneIcon sx={{ fontSize: 20 }} />} title="Contacto">
              <ContactFields tourPrefix="client" descriptionPlaceholder="Ej. Compras, Pagos, Dueño" />
            </SectionCard>

            {/* 7. Estado */}
            <SectionCard icon={<VerifiedUserIcon sx={{ fontSize: 20 }} />} title="Estado">
              <div className="flex flex-col gap-1">
                <div className="flex items-center gap-1.5 mb-1.5">
                  <label className={`${labelCls} !mb-0`}>Estado</label>
                  <HelpTooltip text={STATE_HELP} />
                </div>
                <div className="flex items-center justify-between h-11 bg-surface-low/50 px-4 rounded-lg">
                  <span className="text-sm font-medium text-on-surface-muted">
                    {values.state ? 'Cliente activo' : 'Cliente inactivo'}
                  </span>
                  <Switch
                    checked={values.state}
                    ariaLabel="Cliente activo"
                    onChange={(checked) => setFieldValue('state', checked)}
                  />
                </div>
              </div>
            </SectionCard>

            <FormActions
              onCancel={() => navigate('/client')}
              onBack={() => navigate('/client')}
              confirmType="submit"
              confirmLabel={isSubmitting ? 'Guardando...' : id ? 'Guardar cambios' : 'Registrar Cliente'}
              confirmDisabled={isSubmitting || !validationSchema.isValidSync(values)}
            />

          </Form>
        );
      }}
    </Formik>
    </GoogleMapsProvider>
  );
};

export default ClientForm;
