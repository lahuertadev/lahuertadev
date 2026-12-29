/**
 * Novedad "Auditoría: quién hizo cada cambio y cuándo" (solo superusuario).
 * Listado de cambios → Filtros → Sección y Tipo → Aplicar → se abre un cambio y se ve qué
 * valores cambió. Es solo consulta: no modifica nada.
 *
 * SECTION y CHANGE_TYPE: la sección y el tipo de cambio que se filtran (como aparecen en el filtro).
 * Una modificación muestra cada valor anterior y nuevo (un alta no tiene valores anteriores).
 */
const SECTION = process.env.VIDEO_SECTION || 'Proveedores';
const CHANGE_TYPE = process.env.VIDEO_CHANGE_TYPE || 'Modificación';

module.exports = {
  output: 'auditoria.mp4',

  async run(page, { prepare, start, sleep, click, hover, moveTo, scrollTo }) {
    await prepare('/audit');
    await start();

    // El listado: quién, cuándo, qué sección y qué tipo de cambio
    await sleep(500);
    await hover(page.locator('.MuiDataGrid-row').first(), 800);
    await sleep(1200);

    // Filtros → Sección
    await click(page.getByRole('button', { name: /Filtros/ }).first());
    await sleep(700);
    const section = page.locator('aside select[name="seccion"]');
    await click(section);
    await section.selectOption({ label: SECTION });
    await sleep(500);
    const changeType = page.locator('aside select[name="tipo"]');
    await click(changeType);
    await changeType.selectOption({ label: CHANGE_TYPE });
    await sleep(600);
    await click(page.getByRole('button', { name: 'Aplicar Filtros' }));
    await page.waitForLoadState('networkidle');
    await sleep(1000);

    // Se abre un cambio: qué valores cambió, quién y cuándo
    const firstRow = page.locator('.MuiDataGrid-row').first();
    await firstRow.waitFor();
    await hover(firstRow, 600);
    await sleep(500);
    await click(firstRow.locator('[data-tour="grid-detail"]').first().or(firstRow.locator('button').first()).first());
    await page.waitForURL(/\/audit\/detail\//);
    await page.waitForLoadState('networkidle');
    await sleep(1500);

    // Qué cambió: valor anterior → valor nuevo
    const changes = page.getByText('Qué cambió').first();
    await scrollTo(changes, 160);
    await hover(changes, 700);
    await sleep(2500);
    await moveTo(900, 300, 600);
    await sleep(300);
  },
};
