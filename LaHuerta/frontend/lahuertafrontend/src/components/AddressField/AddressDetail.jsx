import React from 'react';
import { APILoadingStatus, useApiLoadingStatus } from '@vis.gl/react-google-maps';
import { DetailField } from '../DetailSection';
import AddressMap from './AddressMap';
import { formatProvince, googleMapsUrl, hasLocation } from '../../utils/address';

/**
 * AddressDetail — una dirección en un detalle: los datos a la izquierda y el mapa a la derecha
 * (en mobile, debajo). Ocupa el ancho de una DetailSection de 3 columnas.
 */
export default function AddressDetail({ address }) {
  const status = useApiLoadingStatus();
  const located = hasLocation(address);
  const mapsUrl = googleMapsUrl(address);
  return (
    <div className="md:col-span-3 grid grid-cols-1 md:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] gap-6">
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-6 content-start">
        <div className="col-span-2 sm:col-span-3">
          <DetailField label="Dirección" value={address.direccion_formateada} />
        </div>
        <DetailField label="Piso o depto" value={address.piso_depto} />
        <DetailField label="Referencia para la entrega" value={address.referencia} />
        <DetailField label="Localidad" value={address.localidad} />
        <DetailField label="Partido" value={address.partido} />
        <DetailField label="Provincia" value={formatProvince(address.provincia)} />
        <DetailField label="Código postal" value={address.codigo_postal} />
        {mapsUrl && (
          <div className="flex items-end">
            <a href={mapsUrl} target="_blank" rel="noopener noreferrer" className="text-sm font-semibold text-accent hover:underline">
              Ver en Google Maps
            </a>
          </div>
        )}
      </div>
      <div
        className="relative min-h-[200px] rounded-lg overflow-hidden border border-border-subtle"
        aria-label={located ? `Mapa con la ubicación de ${address.direccion_formateada}` : undefined}
      >
        {located && status === APILoadingStatus.LOADED ? (
          <AddressMap address={address} />
        ) : (
          <div className="absolute inset-0 grid place-items-center p-4 text-center text-sm bg-surface-low text-on-surface-muted">
            {located ? 'El mapa no está disponible.' : 'Sin ubicación en el mapa.'}
          </div>
        )}
      </div>
    </div>
  );
}
