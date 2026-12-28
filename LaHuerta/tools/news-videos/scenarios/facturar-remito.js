/**
 * Novedad "Facturar el remito del día sin duplicar la deuda" (DEV-165).
 * Nueva factura → cliente → remito a facturar → productos cargados → Confirmar (sin hacer clic:
 * no se emite nada en ARCA).
 *
 * CLIENT_SEARCH: un cliente con remitos sin facturar en la base local.
 */
const CLIENT_SEARCH = process.env.VIDEO_CLIENT || 'Don Pepe';

module.exports = {
  output: 'facturar-remito.mp4',

  async run(page, { prepare, start, sleep, click, hover, type, scrollTo, moveTo }) {
    await prepare('/bill');
    await start();

    await sleep(700);
    await click(page.getByRole('button', { name: /nueva factura/i }).first());
    await page.waitForURL(/\/bill\/create/);
    await page.waitForLoadState('networkidle');
    await sleep(600);

    // Cliente
    const clientInput = page.locator('[data-tour="bill-client"] input');
    await click(clientInput);
    await type(CLIENT_SEARCH);
    const option = page.locator('[role="listbox"] [role="option"]').first();
    await option.waitFor();
    await sleep(400);
    await click(option);
    await page.waitForLoadState('networkidle');
    await sleep(700);

    // El tipo de facturación se completa solo: se señala
    await hover(page.locator('[data-tour="bill-type"] input'), 500);
    await sleep(700);

    // Remito a facturar (select nativo: se elige el primer remito pendiente)
    const deliveryNote = page.locator('#delivery_note');
    await deliveryNote.waitFor();
    await click(deliveryNote);
    const firstNote = await deliveryNote.locator('option[value]:not([value=""])').first().getAttribute('value');
    await sleep(300);
    await deliveryNote.selectOption(firstNote);
    await page.waitForLoadState('networkidle');
    await sleep(1200);

    // Productos del remito ya cargados: se corrige una cantidad (una devolución)
    const items = page.locator('[data-tour="bill-items"]');
    await scrollTo(items, 140);
    await sleep(500);
    // Se corrige el producto con más cantidad (ej. se devolvió un bulto), así se ve cambiar el total.
    const quantities = items.locator('input[type="number"]');
    const values = await quantities.evaluateAll((inputs) => inputs.map((input) => Number(input.value) || 0));
    const largest = values.indexOf(Math.max(...values));
    if (largest >= 0 && values[largest] > 1) {
      const quantity = quantities.nth(largest);
      await click(quantity);
      await page.keyboard.press('ControlOrMeta+A');
      await type(String(values[largest] - 1), 160);
      await page.keyboard.press('Tab');
      await sleep(1200);
    }

    // Confirmar: se señala el botón y el total, sin emitir
    const confirm = page.locator('[data-tour="form-confirm"]').first();
    await scrollTo(confirm, 420);
    await sleep(400);
    await hover(confirm, 800);
    await sleep(1800);
    await moveTo(900, 300, 600);
    await sleep(400);
  },
};
