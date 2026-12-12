import React, { useEffect, useId, useRef, useState } from 'react';
import * as Yup from 'yup';
import { APILoadingStatus, useApiLoadingStatus, useMapsLibrary } from '@vis.gl/react-google-maps';
import SearchIcon from '@mui/icons-material/Search';
import PlaceIcon from '@mui/icons-material/PlaceOutlined';
import RequiredMark from '../RequiredMark';
import { FLOOR_MAX_LENGTH, REFERENCE_MAX_LENGTH } from '../../constants/address';
import AddressMap from './AddressMap';
import {
  ADDRESS_SEARCH_DEBOUNCE_MS,
  ADDRESS_SEARCH_MIN_LENGTH,
  GOOGLE_MAPS_API_KEY,
  GOOGLE_MAPS_LANGUAGE,
  GOOGLE_MAPS_REGION,
  PLACE_FIELDS,
} from '../../constants/googleMaps';
import { EMPTY_ADDRESS, formatProvince, googleMapsUrl, hasLocation, isAddressComplete, placeToAddress, roundCoordinate } from '../../utils/address';

export { default as GoogleMapsProvider } from './GoogleMapsProvider';

// Validación de una dirección para el validationSchema del formulario.
export const addressSchema = Yup.object({
  calle: Yup.string().trim().required('La dirección es obligatoria'),
  localidad: Yup.string().trim().required('La localidad es obligatoria'),
  provincia: Yup.string().trim().required('La provincia es obligatoria'),
});

// Partes de la dirección: en el buscador se completan solas; a mano, localidad y provincia son obligatorias.
const PARTS = [
  { field: 'localidad', label: 'Localidad', required: true },
  { field: 'partido', label: 'Partido' },
  { field: 'provincia', label: 'Provincia', required: true },
  { field: 'codigo_postal', label: 'Código postal' },
];

// Al cargar a mano se pierde lo que venía de Google: el backend arma de nuevo la dirección en una línea.
const WITHOUT_GOOGLE = { place_id: null, latitud: null, longitud: null, direccion_formateada: '' };

const inputCls = (hasError, isLocked = false) =>
  isLocked
    ? 'w-full bg-field-locked px-3 py-2.5 rounded-lg border border-field-locked-border text-sm text-on-surface-muted cursor-not-allowed'
    : `w-full bg-surface-low px-3 py-2.5 rounded-lg border text-sm text-on-surface placeholder:text-gray-400 focus:outline-none focus:ring-2 transition-all ${
        hasError
          ? 'border-red-400 ring-2 ring-red-100'
          : 'border-border-subtle focus:border-blue-lahuerta/40 focus:ring-blue-lahuerta/10'
      }`;

const labelCls = 'block text-[0.6875rem] font-bold text-on-surface-muted uppercase tracking-wider mb-1.5';
const linkCls = 'text-xs font-semibold text-accent hover:underline';

const FieldError = ({ error }) => (error ? <p className="mt-1 text-xs text-red-500">{error}</p> : null);

// Recuadro del mapa cuando no hay mapa para mostrar.
const MapMessage = ({ children, warning = false }) => (
  <div
    className={`absolute inset-0 grid place-items-center p-4 text-center text-sm ${
      warning ? 'bg-warning/10 text-on-surface' : 'bg-surface-low text-on-surface-muted'
    }`}
  >
    <div className="max-w-[32ch] space-y-2">{children}</div>
  </div>
);

/**
 * AddressField — dirección con buscador de Google y mapa al costado (en mobile, debajo del buscador).
 * Al elegir una sugerencia se completan la localidad, el partido, la provincia y el código postal, y el
 * mapa muestra el punto (el pin se arrastra para ajustarlo). Sin Google se carga a mano.
 * `value` y `onChange` usan la forma de utils/address (la tabla `direccion` del backend).
 */
export default function AddressField({ value, onChange, onBlur, error, touched, label = 'Dirección', tourId }) {
  const id = useId();
  const address = value || EMPTY_ADDRESS;
  const status = useApiLoadingStatus();
  const places = useMapsLibrary('places');
  const [manual, setManual] = useState(false);
  const [searchFailed, setSearchFailed] = useState(false);
  const [query, setQuery] = useState(address.direccion_formateada || '');
  const [suggestions, setSuggestions] = useState([]);
  const [active, setActive] = useState(-1);
  const sessionToken = useRef(null);
  const lastRequest = useRef(0);
  const debounce = useRef(null);

  const googleDown = Boolean(GOOGLE_MAPS_API_KEY) &&
    (searchFailed || status === APILoadingStatus.FAILED || status === APILoadingStatus.AUTH_FAILURE);
  const isManual = manual || !GOOGLE_MAPS_API_KEY || googleDown;
  const canUseGoogle = Boolean(GOOGLE_MAPS_API_KEY) && !googleDown;

  // Al cargar el cliente a editar (o elegir una sugerencia), el buscador muestra la dirección.
  useEffect(() => {
    if (value?.direccion_formateada) setQuery(value.direccion_formateada);
  }, [value?.direccion_formateada]);

  useEffect(() => () => clearTimeout(debounce.current), []);

  const errors = typeof error === 'string' ? { calle: error } : error || {};
  const showErrors = Boolean(touched);
  // En el buscador, las partes no se editan: su error se muestra debajo del buscador.
  const searchError = showErrors ? (isManual ? errors.calle : errors.calle || errors.localidad || errors.provincia) : null;

  const fetchSuggestions = (text) => {
    clearTimeout(debounce.current);
    if (!places || text.trim().length < ADDRESS_SEARCH_MIN_LENGTH) {
      setSuggestions([]);
      return;
    }
    debounce.current = setTimeout(async () => {
      const request = ++lastRequest.current;
      if (!sessionToken.current) sessionToken.current = new places.AutocompleteSessionToken();
      try {
        const { suggestions: results } = await places.AutocompleteSuggestion.fetchAutocompleteSuggestions({
          input: text,
          sessionToken: sessionToken.current,
          includedRegionCodes: [GOOGLE_MAPS_REGION],
          language: GOOGLE_MAPS_LANGUAGE,
          region: GOOGLE_MAPS_REGION,
        });
        if (request !== lastRequest.current) return;
        const predictions = results.map((result) => result.placePrediction).filter(Boolean);
        setSuggestions(predictions);
        setActive(predictions.length ? 0 : -1);
      } catch (err) {
        console.error('Error al buscar direcciones en Google:', err);
        setSearchFailed(true);
        setSuggestions([]);
      }
    }, ADDRESS_SEARCH_DEBOUNCE_MS);
  };

  const pick = async (prediction) => {
    setSuggestions([]);
    try {
      const place = prediction.toPlace();
      await place.fetchFields({ fields: PLACE_FIELDS });
      // La sesión termina al elegir: la próxima búsqueda empieza otra.
      sessionToken.current = null;
      // El piso o depto y la referencia los escribe el usuario: Google no los trae.
      const picked = { ...placeToAddress(place, address.piso_depto), referencia: address.referencia };
      setQuery(picked.direccion_formateada);
      onChange(picked);
    } catch (err) {
      console.error('Error al traer la dirección de Google:', err);
      setSearchFailed(true);
    }
  };

  const handleSearchChange = (event) => {
    const text = event.target.value;
    setQuery(text);
    // Si cambia el texto, la dirección elegida ya no vale: hay que elegir otra sugerencia.
    if (address.calle) onChange({ ...EMPTY_ADDRESS, piso_depto: address.piso_depto, referencia: address.referencia });
    fetchSuggestions(text);
  };

  const handleKeyDown = (event) => {
    if (!suggestions.length) return;
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      setActive((prev) => (prev + 1) % suggestions.length);
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setActive((prev) => (prev - 1 + suggestions.length) % suggestions.length);
    } else if (event.key === 'Enter' && active >= 0) {
      event.preventDefault();
      pick(suggestions[active]);
    } else if (event.key === 'Escape') {
      setSuggestions([]);
    }
  };

  const switchToManual = () => {
    setManual(true);
    setSuggestions([]);
    const street = [address.calle, address.numero].filter(Boolean).join(' ');
    onChange({ ...address, ...WITHOUT_GOOGLE, calle: street, numero: '' });
  };

  const switchToSearch = () => {
    setManual(false);
    setQuery([address.calle, address.localidad, formatProvince(address.provincia)].filter(Boolean).join(', '));
  };

  // A mano, la calle y el número van juntos en la calle.
  const updateManual = (field, text) =>
    onChange({ ...address, ...WITHOUT_GOOGLE, [field]: text, ...(field === 'calle' ? { numero: '' } : {}) });
  const manualStreet = [address.calle, address.numero].filter(Boolean).join(' ');

  const listId = `${id}-suggestions`;
  const optionId = (index) => `${id}-option-${index}`;

  // Aviso sobre el mapa cuando la dirección todavía no tiene punto.
  const mapNote = () => {
    if (hasLocation(address)) return null;
    if (isManual) return 'Dirección cargada a mano, sin ubicación en el mapa.';
    if (address.calle) return 'Esta dirección no tiene ubicación. Buscala y elegila para ubicarla en el mapa.';
    return 'El pin aparece cuando elegís una dirección.';
  };

  const renderMap = () => {
    if (googleDown) {
      return <MapMessage warning>Google no responde. Escribí la dirección y la localidad: el cliente se guarda igual, sin ubicación en el mapa.</MapMessage>;
    }
    if (status !== APILoadingStatus.LOADED) {
      // Sin API key no hay mapa; mientras carga, el recuadro queda vacío.
      if (GOOGLE_MAPS_API_KEY) return <MapMessage />;
      return hasLocation(address) ? (
        <MapMessage>
          <a href={googleMapsUrl(address)} target="_blank" rel="noopener noreferrer" className={linkCls}>Ver en Google Maps</a>
        </MapMessage>
      ) : (
        <MapMessage>Dirección cargada a mano, sin ubicación en el mapa.</MapMessage>
      );
    }
    const note = mapNote();
    return (
      <>
        <AddressMap
          address={address}
          onMove={({ lat, lng }) => onChange({ ...address, latitud: roundCoordinate(lat), longitud: roundCoordinate(lng) })}
        />
        {note && (
          <p className={`absolute left-2 right-2 bottom-2 px-3 py-2 rounded-md text-xs shadow pointer-events-none ${
            address.calle ? 'bg-surface-card text-on-surface border border-warning/60' : 'bg-surface-card/90 text-on-surface-muted'
          }`}>
            {note}
          </p>
        )}
      </>
    );
  };

  return (
    <div
      data-tour={tourId}
      data-tour-complete={isAddressComplete(address) ? 'true' : 'false'}
      className="md:col-span-3 grid grid-cols-1 gap-6 [grid-template-areas:'search'_'map'_'floor'_'parts'] md:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] md:grid-rows-[auto_auto_1fr] md:[grid-template-areas:'search_map'_'floor_map'_'parts_map']"
    >
      {/* Buscador (o calle y número, a mano) */}
      <div className="[grid-area:search] flex flex-col gap-1">
        <label htmlFor={`${id}-search`} className={labelCls}>{label}<RequiredMark /></label>
        <div className="relative">
          <SearchIcon sx={{ fontSize: 18 }} className="absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-muted pointer-events-none" />
          <input
            id={`${id}-search`}
            type="text"
            autoComplete="off"
            value={isManual ? manualStreet : query}
            onChange={isManual ? (e) => updateManual('calle', e.target.value) : handleSearchChange}
            onKeyDown={isManual ? undefined : handleKeyDown}
            onBlur={() => {
              setSuggestions([]);
              onBlur?.();
            }}
            placeholder={isManual ? 'Calle y número' : 'Buscá calle y número'}
            aria-required="true"
            role={isManual ? undefined : 'combobox'}
            aria-autocomplete={isManual ? undefined : 'list'}
            aria-expanded={isManual ? undefined : suggestions.length > 0}
            aria-controls={isManual ? undefined : listId}
            aria-activedescendant={!isManual && active >= 0 && suggestions.length ? optionId(active) : undefined}
            className={`${inputCls(searchError)} pl-9`}
          />
          {!isManual && suggestions.length > 0 && (
            <ul
              id={listId}
              role="listbox"
              className="absolute left-0 right-0 top-full mt-1 z-20 py-1 bg-surface-card border border-border-subtle rounded-lg shadow-lg"
            >
              {suggestions.map((prediction, index) => (
                <li
                  key={prediction.placeId}
                  id={optionId(index)}
                  role="option"
                  aria-selected={index === active}
                  // mousedown y no click: el click llega después del blur, que cierra la lista.
                  onMouseDown={(e) => {
                    e.preventDefault();
                    pick(prediction);
                  }}
                  onMouseEnter={() => setActive(index)}
                  className={`flex gap-2.5 px-3 py-2 min-h-[44px] cursor-pointer ${index === active ? 'bg-surface-low' : ''}`}
                >
                  <PlaceIcon sx={{ fontSize: 18 }} className="mt-0.5 text-on-surface-muted shrink-0" />
                  <span className="min-w-0">
                    <span className="block text-sm font-semibold text-on-surface truncate">{prediction.mainText?.text || prediction.text?.text}</span>
                    <span className="block text-xs text-on-surface-muted truncate">{prediction.secondaryText?.text}</span>
                  </span>
                </li>
              ))}
              <li aria-hidden="true" className="px-3 pt-1 text-[0.6875rem] text-right text-on-surface-muted">Sugerencias de Google</li>
            </ul>
          )}
        </div>
        <FieldError error={searchError} />
        <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
          <p className="text-xs text-on-surface-muted">
            {isManual ? 'Carga manual.' : `Sugerencias de Google desde la ${ADDRESS_SEARCH_MIN_LENGTH}.ª letra.`}
          </p>
          {canUseGoogle && (
            <button type="button" onClick={isManual ? switchToSearch : switchToManual} className={linkCls}>
              {isManual ? 'Buscar con Google' : '¿No la encontrás? Cargala a mano'}
            </button>
          )}
        </div>
      </div>

      {/* Mapa: columna derecha de punta a punta (en mobile, debajo del buscador) */}
      <div
        className="[grid-area:map] relative min-h-[200px] md:min-h-[290px] rounded-lg overflow-hidden border border-border-subtle"
        aria-label={hasLocation(address) ? `Mapa con la ubicación de ${address.direccion_formateada || address.calle}` : undefined}
      >
        {renderMap()}
      </div>

      {/* Piso o depto y referencia: Google no los trae. El piso o depto sale en la factura y el remito; la referencia, no */}
      <div className="[grid-area:floor] grid grid-cols-1 sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)] gap-4">
        <div className="flex flex-col gap-1">
          <label htmlFor={`${id}-floor`} className={labelCls}>Piso o depto</label>
          <input
            id={`${id}-floor`}
            value={address.piso_depto}
            onChange={(e) => onChange({ ...address, piso_depto: e.target.value })}
            maxLength={FLOOR_MAX_LENGTH}
            placeholder="Ej. 3° B, Local 2"
            className={inputCls(false)}
          />
        </div>
        <div className="flex flex-col gap-1">
          <label htmlFor={`${id}-reference`} className={labelCls}>Referencia para la entrega</label>
          <input
            id={`${id}-reference`}
            value={address.referencia}
            onChange={(e) => onChange({ ...address, referencia: e.target.value })}
            maxLength={REFERENCE_MAX_LENGTH}
            placeholder="Ej. Portón verde, tocar timbre 2"
            aria-describedby={`${id}-reference-hint`}
            className={inputCls(false)}
          />
          <span id={`${id}-reference-hint`} className="text-xs text-on-surface-muted">No sale en la factura ni en el remito.</span>
        </div>
      </div>

      {/* Localidad, partido, provincia y código postal */}
      <div className="[grid-area:parts] grid grid-cols-2 sm:grid-cols-4 gap-4 content-start">
        {PARTS.map(({ field, label: partLabel, required }) => (
          <div key={field} className="flex flex-col gap-1">
            <label htmlFor={`${id}-${field}`} className={labelCls}>
              {partLabel}{isManual && required && <RequiredMark />}
            </label>
            <input
              id={`${id}-${field}`}
              // En el buscador la provincia se muestra abreviada (CABA); a mano se edita tal cual se guarda.
              value={!isManual && field === 'provincia' ? formatProvince(address.provincia) : address[field] || ''}
              onChange={(e) => updateManual(field, e.target.value)}
              readOnly={!isManual}
              tabIndex={isManual ? undefined : -1}
              placeholder={isManual ? '' : address.place_id ? 'Sin dato' : 'Se completa sola'}
              aria-required={isManual && required ? 'true' : undefined}
              className={inputCls(isManual && showErrors && errors[field], !isManual)}
            />
            {isManual && showErrors && <FieldError error={errors[field]} />}
          </div>
        ))}
      </div>
    </div>
  );
}
