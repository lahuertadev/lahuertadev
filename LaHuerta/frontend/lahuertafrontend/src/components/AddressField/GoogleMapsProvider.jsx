import React from 'react';
import { APIProvider } from '@vis.gl/react-google-maps';
import { GOOGLE_MAPS_API_KEY, GOOGLE_MAPS_LANGUAGE, GOOGLE_MAPS_REGION } from '../../constants/googleMaps';

/**
 * GoogleMapsProvider — carga Google Maps una vez para los buscadores y mapas que tenga adentro.
 * Sin API key no carga nada: los buscadores pasan a carga manual.
 */
export default function GoogleMapsProvider({ children }) {
  if (!GOOGLE_MAPS_API_KEY) return children;
  return (
    <APIProvider apiKey={GOOGLE_MAPS_API_KEY} language={GOOGLE_MAPS_LANGUAGE} region={GOOGLE_MAPS_REGION}>
      {children}
    </APIProvider>
  );
}
