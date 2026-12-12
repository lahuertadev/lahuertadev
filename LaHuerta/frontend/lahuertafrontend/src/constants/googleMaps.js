// Google Maps Platform (DEV-162): buscador de direcciones (Places API New) y mapa (Maps JavaScript API).
// Se llama desde el navegador; el backend no habla con Google.

// API key restringida al dominio. Sin key, la dirección se carga a mano.
export const GOOGLE_MAPS_API_KEY = process.env.REACT_APP_GOOGLE_MAPS_API_KEY || '';

// Map ID de Google Cloud: lo pide el pin (AdvancedMarker). DEMO_MAP_ID sirve hasta tener uno propio.
export const GOOGLE_MAPS_MAP_ID = process.env.REACT_APP_GOOGLE_MAPS_MAP_ID || 'DEMO_MAP_ID';

export const GOOGLE_MAPS_LANGUAGE = 'es';
export const GOOGLE_MAPS_REGION = 'ar';

// Sugerencias desde la 3.ª letra, con una pausa corta para no pedir una por tecla.
export const ADDRESS_SEARCH_MIN_LENGTH = 3;
export const ADDRESS_SEARCH_DEBOUNCE_MS = 250;

// Datos que se piden del lugar elegido: Google cobra según los campos.
export const PLACE_FIELDS = ['id', 'addressComponents', 'formattedAddress', 'location'];

export const ADDRESS_MAP_ZOOM = 16;

// Sin dirección elegida, el mapa arranca en Ciudadela, donde está La Huerta.
export const DEFAULT_MAP_CENTER = { lat: -34.6333, lng: -58.5333 };
export const DEFAULT_MAP_ZOOM = 14;
