import React, { useState } from 'react';
import PlayCircleIcon from '@mui/icons-material/PlayCircleOutline';
import SpotlightButton from '../SpotlightButton';
import VideoDialog from '../VideoDialog';

/**
 * VideoButton — "Ver video": abre el video del paso a paso en grande (VideoDialog, DEV-166).
 * Lo usan el historial de novedades y las tarjetas de tutoriales.
 *
 * Props:
 *   src       — ruta del video
 *   title     — título del diálogo; también el nombre accesible del botón ("Ver video: …")
 *   label     — texto del botón (default "Ver video")
 *   variant   — variante de SpotlightButton (default outline)
 *   className — clases del botón (tamaño y ancho)
 */
export default function VideoButton({ src, title, label = 'Ver video', variant = 'outline', className = '' }) {
  const [open, setOpen] = useState(false);

  return (
    <>
      <SpotlightButton
        variant={variant}
        onClick={() => setOpen(true)}
        aria-label={`Ver video: ${title}`}
        title={title}
        className={className}
      >
        <PlayCircleIcon sx={{ fontSize: 16 }} />
        {label}
      </SpotlightButton>
      <VideoDialog open={open} onClose={() => setOpen(false)} src={src} title={title} />
    </>
  );
}
