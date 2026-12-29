#!/usr/bin/env node
/**
 * Graba los videos del paso a paso de las novedades del Inicio (DEV-166).
 *
 * Recorre la app local con Playwright, con un cursor visible, y guarda un MP4 por escenario en
 * frontend/lahuertafrontend/public/videos/novedades/. La novedad apunta a ese archivo (campo `video`).
 *
 * Uso (con la app levantada con docker compose):
 *   npm run record                    # todos los escenarios
 *   npm run record -- facturar-remito # uno solo
 *
 * Variables opcionales:
 *   FRONTEND_URL  (default http://localhost:3000)
 *   BACKEND_CONTAINER (default lahuerta_backend)
 *   VIDEO_USER    usuario con el que se graba (default: el primer usuario activo con rol superuser o administrator)
 *   HEADED=1      muestra el navegador mientras graba
 */
const fs = require('fs');
const path = require('path');
const os = require('os');
const { execFileSync } = require('child_process');
const { chromium } = require('playwright');
const ffmpegPath = require('ffmpeg-static');
const { CURSOR_SCRIPT, FPS, createRecorder, createHelpers } = require('./helpers');

const FRONTEND_URL = process.env.FRONTEND_URL || 'http://localhost:3000';
const BACKEND_CONTAINER = process.env.BACKEND_CONTAINER || 'lahuerta_backend';
const OUTPUT_DIR = path.resolve(__dirname, '../../frontend/lahuertafrontend/public/videos/novedades');
const SCENARIOS_DIR = path.join(__dirname, 'scenarios');
const VIEWPORT = { width: 1280, height: 720 };

// Crea una sesión de Django para el usuario de la grabación, sin pasar por la contraseña.
function createSessionKey() {
  const username = process.env.VIDEO_USER || '';
  const code = `
from django.conf import settings
from django.contrib.auth import get_user_model, BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY
from django.contrib.sessions.backends.db import SessionStore
User = get_user_model()
users = User.objects.filter(is_active=True)
user = users.get(username=${JSON.stringify(username)}) if ${JSON.stringify(username)} else (users.filter(role='superuser').first() or users.filter(role='administrator').first())
session = SessionStore()
session[SESSION_KEY] = str(user.pk)
session[BACKEND_SESSION_KEY] = settings.AUTHENTICATION_BACKENDS[0] if getattr(settings, 'AUTHENTICATION_BACKENDS', None) else 'django.contrib.auth.backends.ModelBackend'
session[HASH_SESSION_KEY] = user.get_session_auth_hash()
session.create()
print(session.session_key)
`;
  const output = execFileSync('docker', ['exec', BACKEND_CONTAINER, 'python', 'manage.py', 'shell', '-c', code], { encoding: 'utf8' });
  return output.trim().split('\n').pop();
}

// Fundido al principio y al final: el salto del bucle (del último paso al primero) no se ve como un corte.
const FADE_SECONDS = 0.4;

// Arma el MP4 con los cuadros, cada uno con su duración.
function toMp4(frames, framesDir, mp4Path) {
  const list = frames.map((frame) => `file '${frame.file}'\nduration ${frame.duration.toFixed(4)}`);
  // El concat de ffmpeg ignora la duración del último archivo si no se repite.
  list.push(`file '${frames[frames.length - 1].file}'`);
  const listPath = path.join(framesDir, 'frames.txt');
  fs.writeFileSync(listPath, list.join('\n'));
  const total = frames.reduce((sum, frame) => sum + frame.duration, 0);
  const fades = `fade=t=in:st=0:d=${FADE_SECONDS}:color=white,fade=t=out:st=${(total - FADE_SECONDS).toFixed(3)}:d=${FADE_SECONDS}:color=white`;
  execFileSync(ffmpegPath, [
    '-y', '-loglevel', 'error',
    '-f', 'concat', '-safe', '0', '-i', listPath,
    '-an',
    '-vf', `fps=${FPS},scale=1280:-2:flags=lanczos,${fades}`,
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '24',
    '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
    mp4Path,
  ]);
  return total;
}

async function recordScenario(name, sessionKey) {
  const scenario = require(path.join(SCENARIOS_DIR, `${name}.js`));
  const framesDir = fs.mkdtempSync(path.join(os.tmpdir(), `news-video-${name}-`));
  const browser = await chromium.launch({ channel: 'chrome', headless: !process.env.HEADED });
  const context = await browser.newContext({
    viewport: VIEWPORT,
    deviceScaleFactor: 1,
    locale: 'es-AR',
    colorScheme: 'light',
  });
  const { hostname } = new URL(FRONTEND_URL);
  await context.addCookies([{ name: 'sessionid', value: sessionKey, domain: hostname, path: '/' }]);
  await context.addInitScript(CURSOR_SCRIPT);

  const page = await context.newPage();
  const recorder = createRecorder(page, framesDir);
  const helpers = createHelpers(page, FRONTEND_URL, recorder);
  try {
    // El escenario prepara la pantalla y llama a `start()` cuando empieza lo que se muestra:
    // la carga de la app no entra en el video.
    await scenario.run(page, { ...helpers, start: async () => recorder.start() });
    if (!recorder.frames.length) throw new Error(`El escenario ${name} no llamó a start() o no grabó nada.`);
  } finally {
    await context.close();
    await browser.close();
  }

  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  const mp4Path = path.join(OUTPUT_DIR, scenario.output);
  const seconds = toMp4(recorder.frames, framesDir, mp4Path);
  fs.rmSync(framesDir, { recursive: true, force: true });
  const sizeMb = (fs.statSync(mp4Path).size / 1024 / 1024).toFixed(2);
  console.log(`✔ ${name} → ${path.relative(process.cwd(), mp4Path)} (${seconds.toFixed(1)} s, ${recorder.frames.length} cuadros, ${sizeMb} MB)`);
}

(async () => {
  const requested = process.argv.slice(2);
  const available = fs.readdirSync(SCENARIOS_DIR).filter((f) => f.endsWith('.js')).map((f) => f.replace(/\.js$/, ''));
  const names = requested.length ? requested : available;
  const unknown = names.filter((name) => !available.includes(name));
  if (unknown.length) {
    console.error(`Escenarios inexistentes: ${unknown.join(', ')}. Disponibles: ${available.join(', ')}`);
    process.exit(1);
  }
  const sessionKey = createSessionKey();
  for (const name of names) {
    await recordScenario(name, sessionKey);
  }
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
