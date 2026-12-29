/**
 * Novedad "Un pago para varias compras de un proveedor".
 * Nuevo pago → proveedor → transferencia con el importe → se tildan dos compras pendientes y el
 * importe se reparte solo, de la más vieja a la más nueva → Registrar pago (sin hacer clic).
 *
 * SUPPLIER_SEARCH: un proveedor con al menos dos compras pendientes de pago en la base local.
 */
const SUPPLIER_SEARCH = process.env.VIDEO_SUPPLIER || 'Test Proveedor';
const AMOUNT = process.env.VIDEO_AMOUNT || '300000';

module.exports = {
  output: 'pago-varias-compras.mp4',

  async run(page, { prepare, start, sleep, click, hover, type, scrollTo, moveTo }) {
    await prepare('/purchase-payment');
    await start();

    await sleep(600);
    await click(page.locator('[data-tour="list-add"]').first());
    await page.waitForURL(/\/purchase-payment\/create/);
    await page.waitForLoadState('networkidle');
    await sleep(500);

    // Proveedor: se ve su saldo
    await click(page.locator('#payment-supplier-input'));
    await type(SUPPLIER_SEARCH);
    const option = page.locator('[role="listbox"] [role="option"]').first();
    await option.waitFor();
    await sleep(300);
    await click(option);
    await page.waitForLoadState('networkidle');
    await sleep(800);

    // Tipo de pago (select nativo) e importe
    const paymentType = page.locator('[data-tour="payment-type"] select');
    await click(paymentType);
    const transferValue = await paymentType.locator('option', { hasText: 'Transferencia' }).getAttribute('value');
    await paymentType.selectOption(transferValue);
    await sleep(500);
    await click(page.locator('[data-tour="payment-amount"] input'));
    await type(AMOUNT, 110);
    await sleep(500);

    // Se tildan dos compras: el importe se reparte solo
    const buys = page.locator('[data-tour="payment-buys"]');
    await scrollTo(buys, 120);
    await sleep(400);
    const checkboxes = buys.locator('input[type="checkbox"]');
    const total = await checkboxes.count();
    for (let index = 0; index < Math.min(2, total); index += 1) {
      await click(checkboxes.nth(index));
      await sleep(900);
    }
    await hover(buys, 700);
    await sleep(1800);

    // Saldo después del pago y Registrar pago, sin registrarlo
    const confirm = page.locator('[data-tour="form-confirm"]').first();
    await hover(confirm, 800);
    await sleep(1800);
    await moveTo(900, 300, 600);
    await sleep(300);
  },
};
