# Videos de las novedades (DEV-166)

Graba el video del paso a paso de una novedad del Inicio recorriendo la app local con Playwright,
con un cursor visible. El resultado es un MP4 en `frontend/lahuertafrontend/public/videos/novedades/`,
que se versiona en el repo y llega a producción con el deploy.

## Requisitos
- La app levantada con docker compose (frontend en `localhost:3000`, contenedor `lahuerta_backend`).
- Google Chrome instalado (Playwright usa el Chrome del sistema: no trae Chromium para todas las versiones de macOS).
- `npm install` en esta carpeta (instala Playwright y un ffmpeg).

## Uso
```bash
npm run record                    # todos los escenarios
npm run record -- facturar-remito # uno solo
HEADED=1 npm run record -- facturar-remito   # viendo el navegador
```

Variables opcionales: `FRONTEND_URL`, `BACKEND_CONTAINER`, `VIDEO_USER` (usuario con el que se graba;
por defecto el primer usuario activo con rol superuser o administrator) y las propias de cada escenario (ej. `VIDEO_CLIENT`).

## Cómo funciona
- Abre una sesión de Django para el usuario con `manage.py shell` (no usa contraseñas).
- Arma el video **cuadro por cuadro**, no lo filma en tiempo real: el screencast de Chrome da pocos
  cuadros por segundo y sale trabado. Cada paso del cursor y del scroll es un cuadro de 1/30 s, se
  tarde lo que se tarde en capturarlo; las esperas (`sleep`) se capturan en tiempo real. Lo que pasa
  antes de `start()` y las esperas de red (`waitForLoadState`) no entran en el video.
- El scroll se hace sobre el contenedor de la página (el `<main>` de la app), no sobre la ventana.
- Arma el MP4 (H.264, 1280 px, 30 cuadros por segundo, sin audio) con `ffmpeg-static`, con un fundido
  al principio y al final para que el bucle no se vea cortado.

## Escenario nuevo
Un archivo en `scenarios/<tema>.js` que exporta `output` (nombre del MP4) y `run(page, helpers)`.
Helpers: `goto`, `start`, `click`, `hover`, `type`, `scrollTo`, `moveTo`, `sleep` (ver `helpers.js`).
Referencia: `scenarios/facturar-remito.js`.

- Que dure entre 20 y 30 segundos.
- No confirmar operaciones que tengan efectos reales (ARCA, cuenta corriente, stock): mostrar el botón sin tocarlo.
- Usar datos de la base local que se vean como datos de prueba.

## Revisar el video
Antes de darlo por bueno, mirar una hoja de cuadros (uno cada 1,5 segundos):
```bash
./node_modules/ffmpeg-static/ffmpeg -y -loglevel error \
  -i ../../frontend/lahuertafrontend/public/videos/novedades/<tema>.mp4 \
  -vf "fps=1/1.5,scale=480:-2,tile=3x4" -frames:v 1 /tmp/<tema>.png
```
Que se entienda el flujo, que haga el scroll hasta lo que muestra y que termine en el lugar correcto.

Después, una migración de datos de `novedad` le pone el video a la novedad (`video='/videos/novedades/<tema>.mp4'`).
Si la pantalla tiene tutorial, se le asigna el mismo video (`video` y `video_titulo`, migración de `tutorial`).
Cuándo corresponde un video: regla `.claude/rules/platform-news.md`, sección "Video del paso a paso".
