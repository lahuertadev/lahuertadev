import {
  EMPTY_ADDRESS,
  formatFullAddress,
  formatLocality,
  formatProvince,
  formatShortAddress,
  formatStreet,
  googleMapsUrl,
  isAddressComplete,
  placeToAddress,
  toAddressForm,
  toAddressPayload,
} from './address';

const component = (longText, ...types) => ({ longText, shortText: longText, types });

const place = (components, overrides = {}) => ({
  id: 'place-1',
  addressComponents: components,
  formattedAddress: 'Av. Rivadavia 14500, B1704 Ramos Mejía, Provincia de Buenos Aires, Argentina',
  location: { lat: () => -34.64130012, lng: () => -58.5640049 },
  ...overrides,
});

describe('placeToAddress', () => {
  test('separa la dirección de Google y redondea las coordenadas a 6 decimales', () => {
    const address = placeToAddress(place([
      component('14500', 'street_number'),
      component('Avenida Rivadavia', 'route'),
      component('Ramos Mejía', 'locality', 'political'),
      component('La Matanza', 'administrative_area_level_2', 'political'),
      component('Provincia de Buenos Aires', 'administrative_area_level_1', 'political'),
      component('B1704', 'postal_code'),
    ]), 'Local 2');

    expect(address).toEqual({
      calle: 'Avenida Rivadavia',
      numero: '14500',
      piso_depto: 'Local 2',
      referencia: '',
      localidad: 'Ramos Mejía',
      partido: 'La Matanza',
      provincia: 'Buenos Aires',
      codigo_postal: 'B1704',
      direccion_formateada: 'Av. Rivadavia 14500, B1704 Ramos Mejía, Provincia de Buenos Aires',
      place_id: 'place-1',
      latitud: -34.6413,
      longitud: -58.564005,
    });
  });

  test('en CABA la localidad es el barrio y el partido, la comuna', () => {
    // Forma real en que Google devuelve una dirección de CABA.
    const address = placeToAddress(place([
      component('1500', 'street_number'),
      component('Avenida Corrientes', 'route'),
      component('San Nicolás', 'sublocality_level_1', 'sublocality', 'political'),
      component('Ciudad Autónoma de Buenos Aires', 'locality', 'political'),
      component('Comuna 1', 'administrative_area_level_2', 'political'),
      component('Ciudad Autónoma de Buenos Aires', 'administrative_area_level_1', 'political'),
      component('C1048', 'postal_code'),
    ]));

    expect(address.localidad).toBe('San Nicolás');
    expect(address.partido).toBe('Comuna 1');
    expect(address.provincia).toBe('Ciudad Autónoma de Buenos Aires');
    expect(address.codigo_postal).toBe('C1048');
  });

  test('un lugar sin calle usa la primera parte de su dirección, y guarda el partido aunque sea igual a la localidad', () => {
    const address = placeToAddress(place([
      component('Morón', 'locality', 'political'),
      component('Morón', 'administrative_area_level_2', 'political'),
      component('Provincia de Buenos Aires', 'administrative_area_level_1', 'political'),
    ], { formattedAddress: 'Mercado de Morón, Morón, Provincia de Buenos Aires, Argentina', location: null }));

    expect(address.calle).toBe('Mercado de Morón');
    expect(address.numero).toBe('');
    expect(address.partido).toBe('Morón');
    expect(address.latitud).toBeNull();
  });
});

describe('formulario ↔ backend', () => {
  test('toAddressForm pasa los nulos a vacío y sin dirección devuelve una vacía', () => {
    expect(toAddressForm(null)).toEqual(EMPTY_ADDRESS);
    expect(toAddressForm({ id: 3, calle: 'Mitre', numero: null, latitud: '-34.600000' })).toEqual({
      ...EMPTY_ADDRESS, calle: 'Mitre', latitud: '-34.600000',
    });
  });

  test('toAddressPayload manda los opcionales vacíos en null y recorta los espacios', () => {
    expect(toAddressPayload({ ...EMPTY_ADDRESS, calle: ' Mitre 100 ', localidad: 'Morón', provincia: 'Buenos Aires', piso_depto: '  ' })).toEqual({
      calle: 'Mitre 100',
      numero: null,
      piso_depto: null,
      referencia: null,
      localidad: 'Morón',
      partido: null,
      provincia: 'Buenos Aires',
      codigo_postal: null,
      direccion_formateada: '',
      place_id: null,
      latitud: null,
      longitud: null,
    });
  });

  test('isAddressComplete pide calle, localidad y provincia', () => {
    expect(isAddressComplete({ calle: 'Mitre', localidad: 'Morón', provincia: 'Buenos Aires' })).toBe(true);
    expect(isAddressComplete({ calle: 'Mitre', localidad: ' ', provincia: 'Buenos Aires' })).toBe(false);
    expect(isAddressComplete(null)).toBe(false);
  });
});

describe('textos y links', () => {
  const address = {
    calle: 'Av. Rivadavia', numero: '14500', piso_depto: 'Local 2', localidad: 'Ramos Mejía', provincia: 'Buenos Aires',
    direccion_formateada: 'Av. Rivadavia 14500, Ramos Mejía, Buenos Aires', latitud: null, longitud: null, place_id: null,
  };

  test('arma la calle, la dirección completa y la corta', () => {
    expect(formatStreet(address)).toBe('Av. Rivadavia 14500, Local 2');
    expect(formatFullAddress(address)).toBe('Av. Rivadavia 14500, Ramos Mejía, Buenos Aires (Local 2)');
    expect(formatShortAddress(address)).toBe('Av. Rivadavia 14500, Ramos Mejía');
    expect(formatStreet(null)).toBe('');
    expect(formatShortAddress(undefined)).toBe('');
  });

  test('el link a Google Maps usa las coordenadas si las tiene y si no, la dirección', () => {
    expect(googleMapsUrl({ ...address, latitud: '-34.641300', longitud: '-58.564000', place_id: 'abc' })).toBe(
      'https://www.google.com/maps/search/?api=1&query=-34.641300%2C-58.564000&query_place_id=abc',
    );
    expect(googleMapsUrl(address)).toBe(
      `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent('Av. Rivadavia 14500, Ramos Mejía, Buenos Aires (Local 2)')}`,
    );
    expect(googleMapsUrl(null)).toBe('');
  });
});

describe('formatProvince', () => {
  test('muestra CABA en lugar de Ciudad Autónoma de Buenos Aires y deja igual las demás', () => {
    expect(formatProvince('Ciudad Autónoma de Buenos Aires')).toBe('CABA');
    expect(formatProvince('Ciudad Autónoma De Buenos Aires')).toBe('CABA');
    expect(formatProvince('Buenos Aires')).toBe('Buenos Aires');
    expect(formatProvince(null)).toBe('');
  });
});

describe('formatLocality', () => {
  test('junta la localidad y el partido, sin repetir el nombre si son iguales', () => {
    expect(formatLocality({ localidad: 'Ramos Mejía', partido: 'La Matanza' })).toBe('Ramos Mejía - La Matanza');
    expect(formatLocality({ localidad: 'Morón', partido: 'Morón' })).toBe('Morón');
    expect(formatLocality({ localidad: 'Morón', partido: null })).toBe('Morón');
    expect(formatLocality(null)).toBe('');
  });
});
