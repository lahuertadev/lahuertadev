/**
 * Grabación cuadro por cuadro y acciones "humanas" para los escenarios de los videos.
 *
 * El video no se filma en tiempo real (el screencast de Chrome da pocos cuadros por segundo y
 * sale trabado): cada paso del cursor y del scroll es un cuadro de 1/30 s, se tarde lo que se
 * tarde en capturarlo. Las esperas (`sleep`) se capturan en tiempo real.
 *
 * Playwright no dibuja el puntero: se inyecta uno que sigue al mouse y marca cada clic.
 */
const path = require('path');

const FPS = 30;
const FRAME_SECONDS = 1 / FPS;

const CURSOR_SCRIPT = `
(() => {
  const install = () => {
    if (document.getElementById('__video-cursor')) return;
    const cursor = document.createElement('div');
    cursor.id = '__video-cursor';
    cursor.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24"><path d="M3 2 L3 19 L7.5 14.8 L10.6 21.5 L13.4 20.2 L10.4 13.7 L16.6 13.7 Z" fill="#111" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/></svg>';
    Object.assign(cursor.style, {
      position: 'fixed', left: '640px', top: '360px', width: '24px', height: '24px', zIndex: 2147483647,
      pointerEvents: 'none', transform: 'translate(-3px, -2px)', filter: 'drop-shadow(0 1px 2px rgba(0,0,0,.35))',
    });
    document.documentElement.appendChild(cursor);
    document.addEventListener('mousemove', (event) => {
      cursor.style.left = event.clientX + 'px';
      cursor.style.top = event.clientY + 'px';
    }, true);
    document.addEventListener('mousedown', (event) => {
      const ripple = document.createElement('div');
      Object.assign(ripple.style, {
        position: 'fixed', left: (event.clientX - 18) + 'px', top: (event.clientY - 18) + 'px',
        width: '36px', height: '36px', borderRadius: '50%', zIndex: 2147483646, pointerEvents: 'none',
        background: 'rgba(37, 99, 235, .25)', border: '2px solid rgba(37, 99, 235, .7)',
        transition: 'transform .45s ease-out, opacity .45s ease-out', transform: 'scale(.4)', opacity: '1',
      });
      document.documentElement.appendChild(ripple);
      requestAnimationFrame(() => { ripple.style.transform = 'scale(1.3)'; ripple.style.opacity = '0'; });
      setTimeout(() => ripple.remove(), 500);
    }, true);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', install);
  else install();
})();
`;

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const easeInOut = (t) => (t < 0.5 ? 2 * t * t : 1 - ((-2 * t + 2) ** 2) / 2);
const stepsFor = (ms) => Math.max(1, Math.round((ms / 1000) * FPS));

function createRecorder(page, framesDir) {
  const frames = [];
  let recording = false;

  const shoot = async () => {
    const file = path.join(framesDir, `frame-${String(frames.length).padStart(5, '0')}.jpg`);
    await page.screenshot({ path: file, type: 'jpeg', quality: 90 });
    return file;
  };

  // Un cuadro de duración fija (pasos del cursor y del scroll).
  const frame = async () => {
    if (recording) frames.push({ file: await shoot(), duration: FRAME_SECONDS });
  };

  // Espera `ms` capturando lo que pase en la pantalla (transiciones, menús que se abren).
  const hold = async (ms) => {
    if (!recording) return wait(ms);
    const startedAt = Date.now();
    const shots = [];
    do {
      const at = Date.now() - startedAt;
      shots.push({ file: await shoot(), at });
    } while (Date.now() - startedAt < ms);
    shots.forEach((shot, index) => {
      const next = index + 1 < shots.length ? shots[index + 1].at : ms;
      frames.push({ file: shot.file, duration: Math.max(FRAME_SECONDS, (next - shot.at) / 1000) });
    });
    return undefined;
  };

  return {
    frames,
    frame,
    hold,
    start: () => { recording = true; },
    isRecording: () => recording,
  };
}

function createHelpers(page, baseUrl, recorder) {
  let position = { x: 640, y: 360 };

  // Mueve el cursor con aceleración y frenado, como una mano: un cuadro por paso.
  const moveTo = async (x, y, duration = 650) => {
    if (!recorder.isRecording()) {
      await page.mouse.move(x, y);
      position = { x, y };
      return;
    }
    const steps = stepsFor(duration);
    const from = { ...position };
    for (let i = 1; i <= steps; i += 1) {
      const t = easeInOut(i / steps);
      await page.mouse.move(from.x + (x - from.x) * t, from.y + (y - from.y) * t);
      await recorder.frame();
    }
    position = { x, y };
  };

  // Desplaza el contenedor con scroll del elemento (el <main> de la app, no la ventana) hasta
  // dejarlo a `offset` px del borde de arriba del contenedor.
  const scrollTo = async (locator, offset = 120, duration = 900) => {
    const { from, to } = await locator.evaluate((element, off) => {
      let container = element.parentElement;
      const scrolls = (node) => /(auto|scroll)/.test(getComputedStyle(node).overflowY) && node.scrollHeight > node.clientHeight;
      while (container && !scrolls(container)) container = container.parentElement;
      container = container || document.scrollingElement;
      window.__videoScroller = container;
      const containerTop = container === document.scrollingElement ? 0 : container.getBoundingClientRect().top;
      const target = container.scrollTop + element.getBoundingClientRect().top - containerTop - off;
      return { from: container.scrollTop, to: Math.max(0, Math.min(target, container.scrollHeight - container.clientHeight)) };
    }, offset);
    if (Math.abs(to - from) < 2) return;
    const steps = recorder.isRecording() ? stepsFor(duration) : 1;
    for (let i = 1; i <= steps; i += 1) {
      const top = from + (to - from) * easeInOut(i / steps);
      await page.evaluate((y) => { window.__videoScroller.scrollTop = y; }, top);
      await recorder.frame();
    }
  };

  // Centro del elemento; si no está a la vista, primero se desplaza la página hasta él.
  const center = async (locator) => {
    let box = await locator.boundingBox();
    const viewport = page.viewportSize();
    if (!box || box.y < 70 || box.y + box.height > viewport.height - 40) {
      await scrollTo(locator, Math.round(viewport.height / 2.5));
      box = await locator.boundingBox();
    }
    return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
  };

  const hover = async (locator, duration) => {
    const { x, y } = await center(locator);
    await moveTo(x, y, duration);
  };

  const click = async (locator, { pause = 250 } = {}) => {
    await hover(locator);
    await recorder.hold(pause);
    await page.mouse.down();
    await recorder.hold(90);
    await page.mouse.up();
    await recorder.hold(150);
  };

  const type = async (text, delay = 85) => {
    for (const character of text) {
      await page.keyboard.type(character);
      await recorder.hold(delay);
    }
  };

  const goto = async (route) => {
    await page.goto(`${baseUrl}${route}`, { waitUntil: 'networkidle' });
    await page.mouse.move(position.x, position.y);
  };

  // Abre la pantalla lista para grabar: menú lateral cerrado (el contenido ocupa el ancho y se lee
  // mejor en el video chico del Inicio) y, si tiene listado, con las filas ya cargadas.
  const prepare = async (route) => {
    await goto(route);
    const closeMenu = page.getByRole('button', { name: 'Cerrar menú' });
    await closeMenu.waitFor({ timeout: 20000 });
    await closeMenu.click();
    await page.getByRole('button', { name: 'open drawer' }).waitFor();
    if (await page.locator('.MuiDataGrid-root').count()) {
      await page.locator('.MuiDataGrid-row').first().waitFor({ timeout: 20000 });
    }
    await page.waitForLoadState('networkidle');
    await page.mouse.move(640, 360);
    position = { x: 640, y: 360 };
    await wait(800);
  };

  return { sleep: recorder.hold, moveTo, hover, click, type, scrollTo, goto, prepare };
}

module.exports = { CURSOR_SCRIPT, FPS, createRecorder, createHelpers };
