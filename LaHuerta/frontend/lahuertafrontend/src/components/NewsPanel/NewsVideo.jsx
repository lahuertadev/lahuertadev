import React, { useEffect, useRef, useState } from 'react';
import OpenInFullIcon from '@mui/icons-material/OpenInFull';
import VideoDialog, { speedLabel } from '../VideoDialog';
import { VIDEO_SPEEDS } from '../../constants/videos';

const prefersReducedMotion = () => Boolean(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches);

const overlayButtonCls = 'flex h-8 items-center justify-center rounded-full border border-news-border bg-surface-card/90 text-news-accent shadow-sm transition-colors hover:bg-surface-card';

/**
 * Video del paso a paso de una novedad en el carrusel del Inicio (DEV-166): en reproducción
 * automática, sin sonido y en bucle, con un botón para verlo en grande (VideoDialog). Con
 * "reducir movimiento" del sistema no arranca solo: se muestran los controles para reproducirlo.
 *
 * Velocidad (VIDEO_SPEEDS): en el video chico, un botón que pasa a la siguiente; en grande,
 * todas a la vista. La misma velocidad vale para los dos.
 *
 * Props:
 *   src        — ruta del video (campo `video` de la novedad)
 *   title      — título de la novedad (texto del video para lectores de pantalla)
 *   onDuration — (opcional) (segundos) => void: lo que tarda en verse entero a la velocidad elegida
 *   onExpandedChange — (opcional) (bool) => void, al abrir o cerrar el video en grande
 */
export default function NewsVideo({ src, title, onDuration, onExpandedChange }) {
  const [expanded, setExpandedState] = useState(false);
  const [speed, setSpeed] = useState(VIDEO_SPEEDS[0]);
  const [duration, setDuration] = useState(0);
  const videoRef = useRef(null);
  const reducedMotion = prefersReducedMotion();

  const setExpanded = (value) => {
    setExpandedState(value);
    onExpandedChange?.(value);
  };

  // playbackRate se pierde al cargar el video: se aplica en cada cambio y al cargar los metadatos.
  const applySpeed = (video) => {
    if (!video) return;
    video.defaultPlaybackRate = speed;
    video.playbackRate = speed;
  };

  useEffect(() => {
    applySpeed(videoRef.current);
    if (duration) onDuration?.(duration / speed);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speed, duration]);

  const nextSpeed = () => {
    const index = VIDEO_SPEEDS.indexOf(speed);
    setSpeed(VIDEO_SPEEDS[(index + 1) % VIDEO_SPEEDS.length]);
  };

  return (
    <>
      <div className="relative aspect-video w-full overflow-hidden rounded-xl border border-news-border bg-surface-card">
        <video
          ref={videoRef}
          src={src}
          aria-label={`Video del paso a paso: ${title}`}
          autoPlay={!reducedMotion}
          controls={reducedMotion}
          muted
          loop
          playsInline
          preload="metadata"
          onLoadedMetadata={(event) => {
            applySpeed(event.currentTarget);
            setDuration(event.currentTarget.duration);
          }}
          className="h-full w-full object-cover"
        />
        <button
          type="button"
          aria-label="Ver video en grande"
          title="Ver en grande"
          onClick={() => setExpanded(true)}
          className={`${overlayButtonCls} absolute right-2 top-2 w-8`}
        >
          <OpenInFullIcon sx={{ fontSize: 16 }} />
        </button>
        {/* Con controles nativos (reducir movimiento) la velocidad va arriba, para no taparlos. */}
        <button
          type="button"
          aria-label={`Velocidad ${speedLabel(speed)}. Cambiar velocidad`}
          title="Cambiar velocidad"
          onClick={nextSpeed}
          className={`${overlayButtonCls} absolute right-2 min-w-[3.25rem] px-2 text-xs font-bold tabular-nums ${
            reducedMotion ? 'top-12' : 'bottom-2'
          }`}
        >
          {speedLabel(speed)}
        </button>
      </div>

      <VideoDialog
        open={expanded}
        onClose={() => setExpanded(false)}
        src={src}
        title={title}
        speed={speed}
        onSpeedChange={setSpeed}
      />
    </>
  );
}
