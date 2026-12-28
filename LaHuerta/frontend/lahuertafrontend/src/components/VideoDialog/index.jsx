import React, { useEffect, useId, useRef, useState } from 'react';
import Dialog from '@mui/material/Dialog';
import CloseIcon from '@mui/icons-material/Close';
import { VIDEO_SPEEDS } from '../../constants/videos';

// x1, x1.25, x1.50, x1.75, x2
export const speedLabel = (speed) => `x${Number.isInteger(speed) ? speed : speed.toFixed(2)}`;

/**
 * VideoDialog — video del paso a paso en grande (DEV-166), con controles, sin sonido y en bucle,
 * y las velocidades (VIDEO_SPEEDS) a la vista. Lo usan las novedades (carrusel del Inicio e
 * historial) y los tutoriales.
 *
 * Props:
 *   open, onClose — visible / al cerrar
 *   src           — ruta del video (ej. /videos/novedades/facturar-remito.mp4)
 *   title         — título del diálogo (y su nombre para lectores de pantalla)
 *   speed, onSpeedChange — (opcional) velocidad controlada desde afuera, para compartirla con otro
 *                   video (ej. el chico del carrusel). Sin ellas, la maneja el diálogo.
 */
export default function VideoDialog({ open, onClose, src, title, speed: controlledSpeed, onSpeedChange }) {
  const [ownSpeed, setOwnSpeed] = useState(VIDEO_SPEEDS[0]);
  const speed = controlledSpeed ?? ownSpeed;
  const setSpeed = onSpeedChange ?? setOwnSpeed;
  const videoRef = useRef(null);
  const titleId = useId();

  // playbackRate se pierde al cargar el video: se aplica en cada cambio y al cargar los metadatos.
  const applySpeed = (video) => {
    if (!video) return;
    video.defaultPlaybackRate = speed;
    video.playbackRate = speed;
  };

  useEffect(() => {
    applySpeed(videoRef.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speed, open]);

  return (
    <Dialog
      open={open}
      onClose={onClose}
      aria-labelledby={titleId}
      PaperProps={{
        style: { borderRadius: '18px', width: 'min(1100px, calc(100vw - 32px))', maxWidth: 'none', margin: '16px' },
      }}
    >
      <div className="flex flex-col gap-3 bg-surface-card p-3 sm:p-4">
        <div className="flex items-center justify-between gap-3">
          <p id={titleId} className="truncate text-sm font-bold text-on-surface">{title}</p>
          <button
            type="button"
            aria-label="Cerrar video"
            onClick={onClose}
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-on-surface-muted transition-colors hover:bg-news-accent/10 hover:text-news-accent"
          >
            <CloseIcon sx={{ fontSize: 18 }} />
          </button>
        </div>
        <video
          ref={videoRef}
          src={src}
          aria-label={`Video del paso a paso: ${title}`}
          autoPlay
          controls
          muted
          loop
          playsInline
          onLoadedMetadata={(event) => applySpeed(event.currentTarget)}
          className="aspect-video w-full rounded-lg bg-black"
        />
        <div role="group" aria-label="Velocidad del video" className="flex flex-wrap items-center justify-center gap-1.5">
          {VIDEO_SPEEDS.map((option) => (
            <button
              key={option}
              type="button"
              aria-pressed={option === speed}
              onClick={() => setSpeed(option)}
              className={`min-w-[3.5rem] rounded-full border px-3 py-1 text-xs font-bold tabular-nums transition-colors ${
                option === speed
                  ? 'border-news-accent bg-news-accent text-news-on-accent'
                  : 'border-news-border text-news-accent hover:bg-news-accent/10'
              }`}
            >
              {speedLabel(option)}
            </button>
          ))}
        </div>
      </div>
    </Dialog>
  );
}
