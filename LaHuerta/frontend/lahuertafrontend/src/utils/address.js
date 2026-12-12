// Direcciones del cliente (DEV-162): misma forma que la tabla `direccion` del backend.

export const EMPTY_ADDRESS = {
  calle: '',
  numero: '',
  piso_depto: '',
  referencia: '',
  localidad: '',
  partido: '',
  provincia: '',
  codigo_postal: '',
  direccion_formateada: '',
  place_id: null,
  latitud: null,
  longitud: null,
};

// El backend guarda las coordenadas con 6 decimales y rechaza más.
const COORDINATE_DECIMALS = 6;
const FORMATTED_ADDRESS_MAX_LENGTH = 255;
const PROVINCE_PREFIX = /^Provincia de /i;
const CABA = 'Ciudad Autónoma de Buenos Aires';
const CABA_SHORT = 'CABA';

//* Provincia para mostrar: la base guarda "Ciudad Autónoma de Buenos Aires" y en pantalla va "CABA".
//* Sin distinguir mayúsculas: a mano se guarda "Ciudad Autónoma De Buenos Aires".
export const formatProvince = (province) =>
  (province?.toLowerCase() === CABA.toLowerCase() ? CABA_SHORT : province || '');

//* Dirección del backend → valores del formulario (los nulos pasan a '' para los inputs).
export const toAddressForm = (address) => {
  if (!address) return { ...EMPTY_ADDRESS };
  const form = { ...EMPTY_ADDRESS };
  Object.keys(EMPTY_ADDRESS).forEach((key) => {
    if (address[key] != null) form[key] = address[key];
  });
  return form;
};

//* Valores del formulario → dirección para el backend (lo vacío va como null).
export const toAddressPayload = (address) => {
  const payload = {};
  Object.keys(EMPTY_ADDRESS).forEach((key) => {
    const value = address?.[key];
    payload[key] = typeof value === 'string' ? value.trim() || null : value ?? null;
  });
  payload.calle = payload.calle || '';
  payload.localidad = payload.localidad || '';
  payload.provincia = payload.provincia || '';
  payload.direccion_formateada = payload.direccion_formateada || '';
  return payload;
};

//* Tiene ubicación en el mapa.
export const hasLocation = (address) => address?.latitud != null && address?.longitud != null;

//* Calle y número, con el piso o depto si tiene. Ej.: "Av. Rivadavia 14500, Local 2".
export const formatStreet = (address) => {
  if (!address) return '';
  const street = [address.calle, address.numero].filter(Boolean).join(' ');
  return [street, address.piso_depto].filter(Boolean).join(', ');
};

//* Localidad y partido para la factura y el remito, sin repetir el nombre si son iguales (ej. "Morón").
export const formatLocality = (address) => {
  if (!address) return '';
  const county = address.partido !== address.localidad ? address.partido : '';
  return [address.localidad, county].filter(Boolean).join(' - ');
};

//* Dirección completa en una línea, con el piso o depto si tiene.
export const formatFullAddress = (address) => {
  if (!address) return '';
  const full = address.direccion_formateada || [formatStreet(address), address.localidad, formatProvince(address.provincia)].filter(Boolean).join(', ');
  return address.piso_depto && !full.includes(address.piso_depto) ? `${full} (${address.piso_depto})` : full;
};

//* Calle, número y localidad, para listados. Ej.: "Av. Rivadavia 14500, Ramos Mejía".
export const formatShortAddress = (address) =>
  address ? [[address.calle, address.numero].filter(Boolean).join(' '), address.localidad].filter(Boolean).join(', ') : '';

//* Link a Google Maps: un enlace común, no usa la API ni tiene costo.
export const googleMapsUrl = (address) => {
  if (!address) return '';
  const query = hasLocation(address) ? `${address.latitud},${address.longitud}` : formatFullAddress(address);
  if (!query) return '';
  const placeId = address.place_id ? `&query_place_id=${encodeURIComponent(address.place_id)}` : '';
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query)}${placeId}`;
};

//* Redondea una coordenada a los decimales que guarda el backend.
export const roundCoordinate = (value) => Number(Number(value).toFixed(COORDINATE_DECIMALS));

//* Lugar de Google (Places API New: addressComponents, location, formattedAddress, id) → dirección.
//* `floor` es el piso o depto que ya había escrito el usuario: Google no lo trae.
export const placeToAddress = (place, floor = '') => {
  const components = place.addressComponents || [];
  const get = (...types) => components.find((c) => types.some((type) => c.types.includes(type)))?.longText || '';

  const province = get('administrative_area_level_1').replace(PROVINCE_PREFIX, '');
  const isCaba = province === CABA;
  const formatted = (place.formattedAddress || '').replace(/, Argentina$/, '');
  // En CABA, la localidad es el barrio (sublocality) y el partido, la comuna (administrative_area_level_2).
  const district = isCaba
    ? get('sublocality_level_1', 'sublocality', 'neighborhood') || get('locality')
    : get('locality') || get('sublocality_level_1', 'sublocality') || get('administrative_area_level_2');
  const county = get('administrative_area_level_2');
  const location = place.location;

  return {
    ...EMPTY_ADDRESS,
    // Un lugar sin calle (ej. un mercado) usa la primera parte de su dirección.
    calle: get('route') || formatted.split(',')[0] || '',
    numero: get('street_number'),
    piso_depto: floor,
    localidad: district,
    partido: county,
    provincia: province,
    codigo_postal: get('postal_code'),
    direccion_formateada: formatted.slice(0, FORMATTED_ADDRESS_MAX_LENGTH),
    place_id: place.id || null,
    latitud: location ? roundCoordinate(location.lat()) : null,
    longitud: location ? roundCoordinate(location.lng()) : null,
  };
};

//* La dirección tiene lo que el backend exige: calle, localidad y provincia.
export const isAddressComplete = (address) =>
  Boolean(address?.calle?.trim() && address?.localidad?.trim() && address?.provincia?.trim());
