/**
 * Tutorial "Facturación": las acciones del listado (ver y descargar el PDF) y cómo hacer una factura.
 * Listado → lupa y flecha de la primera fila → Nueva factura → cliente → tipo → un producto con su
 * cantidad y tipo de venta → Confirmar (sin hacer clic: no se emite nada en ARCA).
 *
 * VIDEO_CLIENT: un cliente con lista de precios en la base local, así el precio se completa solo.
 * VIDEO_PRODUCT / VIDEO_SALE_TYPE: un producto con precio en esa lista y su tipo de venta.
 */
const CLIENT_SEARCH = process.env.VIDEO_CLIENT || 'Don Pepe';
const PRODUCT_SEARCH = process.env.VIDEO_PRODUCT || 'Papa';
const SALE_TYPE = process.env.VIDEO_SALE_TYPE || 'Bulto';

module.exports = {
  output: 'facturacion.mp4',

  async run(page, { prepare, start, sleep, click, hover, type, scrollTo, moveTo }) {
    await prepare('/bill');
    await page.locator('[data-tour="grid-download"]').first().waitFor();
    await start();

    // Acciones de la fila: la lupa abre el comprobante y la flecha descarga el PDF.
    await sleep(600);
    await hover(page.locator('[data-tour="grid-detail"]').first(), 600);
    await sleep(1100);
    await hover(page.locator('[data-tour="grid-download"]').first(), 500);
    await sleep(1400);

    await click(page.getByRole('button', { name: /nueva factura/i }).first());
    await page.waitForURL(/\/bill\/create/);
    await page.waitForLoadState('networkidle');
    await sleep(600);

    // Cliente
    const clientInput = page.locator('[data-tour="bill-client"] input');
    await click(clientInput);
    await type(CLIENT_SEARCH);
    const clientOption = page.locator('[role="listbox"] [role="option"]').first();
    await clientOption.waitFor();
    await sleep(400);
    await click(clientOption);
    await page.waitForLoadState('networkidle');
    await sleep(700);

    // El tipo de facturación se completa solo según la condición de IVA: se señala
    await hover(page.locator('[data-tour="bill-type"] input'), 500);
    await sleep(900);

    // Producto, cantidad y tipo de venta: el precio sale de la lista del cliente
    const items = page.locator('[data-tour="bill-items"]');
    await scrollTo(items, 140);
    await sleep(400);
    await click(page.locator('#producto_0'));
    await type(PRODUCT_SEARCH);
    const productOption = page.locator('[role="listbox"] [role="option"]').first();
    await productOption.waitFor();
    await sleep(300);
    await click(productOption);
    await sleep(500);

    const quantity = items.locator('input[type="number"]').first();
    await click(quantity);
    await type('3', 160);
    await sleep(400);

    const saleType = items.locator('select[name="tipo_venta_0"]');
    await click(saleType);
    await sleep(300);
    await saleType.selectOption({ label: SALE_TYPE });
    await page.waitForLoadState('networkidle');
    await sleep(1400);

    // Confirmar: se señala el botón con el total, sin emitir
    const confirm = page.locator('[data-tour="form-confirm"]').first();
    await scrollTo(confirm, 420);
    await sleep(400);
    await hover(confirm, 800);
    await sleep(1800);
    await moveTo(900, 300, 600);
    await sleep(400);
  },
};
