/**
 * Novedad "Buscar la dirección del cliente con Google Maps".
 * Nuevo cliente → Dirección → se escribe calle y número → se elige una sugerencia de Google →
 * se completan solos la localidad, el partido, la provincia, el código postal y el mapa.
 * No se guarda el cliente.
 *
 * Necesita la clave de Google Maps del frontend (REACT_APP_GOOGLE_MAPS_API_KEY) y conexión.
 * ADDRESS: una dirección pública cualquiera (no la de un cliente real).
 */
const ADDRESS = process.env.VIDEO_ADDRESS || 'Av Rivadavia 5000';

module.exports = {
  output: 'direccion-google.mp4',

  async run(page, { prepare, start, sleep, click, hover, type, scrollTo, moveTo }) {
    await prepare('/client');
    await start();

    await sleep(600);
    await click(page.locator('[data-tour="list-add"]').first());
    await page.waitForURL(/\/client\/create/);
    await page.waitForLoadState('networkidle');
    await sleep(600);

    // Dirección: calle y número
    const address = page.locator('[data-tour="client-address"]');
    await scrollTo(address, 90);
    await sleep(400);
    await click(address.locator('input[role="combobox"]'));
    await type(ADDRESS, 110);

    // Sugerencias de Google: se elige la primera
    const suggestion = address.locator('[role="option"]').first();
    await suggestion.waitFor({ timeout: 15000 });
    await sleep(900);
    await click(suggestion);
    await page.waitForLoadState('networkidle');
    await sleep(1500);

    // Se completaron solos la localidad, el partido, la provincia y el código postal
    const city = address.getByText('Localidad', { exact: false }).first();
    await hover(city, 700);
    await sleep(900);
    await hover(address.getByText('Código postal', { exact: false }).first(), 900);
    await sleep(900);

    // Y el mapa con el punto de la dirección
    const map = address.locator('.gm-style').first();
    await map.waitFor({ timeout: 15000 });
    await hover(map, 900);
    await sleep(2500);
    await moveTo(640, 300, 600);
    await sleep(300);
  },
};
