import React from 'react';
import { AdvancedMarker, ColorScheme, ControlPosition, Map, MapControl, useMap } from '@vis.gl/react-google-maps';
import { useThemeMode } from '../../context/ThemeModeContext';
import { ADDRESS_MAP_ZOOM, DEFAULT_MAP_CENTER, DEFAULT_MAP_ZOOM, GOOGLE_MAPS_MAP_ID } from '../../constants/googleMaps';
import { hasLocation } from '../../utils/address';

const CenterButton = ({ position }) => {
  const map = useMap();
  return (
    <MapControl position={ControlPosition.TOP_RIGHT}>
      <button
        type="button"
        onClick={() => map?.panTo(position)}
        className="m-2 h-8 px-3 rounded-md bg-white text-xs font-semibold text-gray-800 shadow"
      >
        Centrar
      </button>
    </MapControl>
  );
};

/**
 * AddressMap — mapa de Google con el pin de la dirección. Se arrastra con el mouse o el dedo.
 * Con `onMove`, el pin también se arrastra para ajustar el punto exacto.
 * Sin ubicación, muestra Ciudadela sin pin.
 */
export default function AddressMap({ address, onMove }) {
  const { mode } = useThemeMode();
  const located = hasLocation(address);
  const position = located ? { lat: Number(address.latitud), lng: Number(address.longitud) } : DEFAULT_MAP_CENTER;
  return (
    // La key vuelve a armar el mapa al elegir otra dirección o cambiar de tema.
    <Map
      key={`${located ? address.place_id || 'located' : 'default'}-${mode}`}
      defaultCenter={position}
      defaultZoom={located ? ADDRESS_MAP_ZOOM : DEFAULT_MAP_ZOOM}
      mapId={GOOGLE_MAPS_MAP_ID}
      colorScheme={mode === 'dark' ? ColorScheme.DARK : ColorScheme.LIGHT}
      gestureHandling="cooperative"
      disableDefaultUI
      zoomControl
      clickableIcons={false}
      className="absolute inset-0"
    >
      {located && (
        <AdvancedMarker
          position={position}
          draggable={Boolean(onMove)}
          onDragEnd={(event) => event.latLng && onMove({ lat: event.latLng.lat(), lng: event.latLng.lng() })}
        />
      )}
      <CenterButton position={position} />
    </Map>
  );
}
