import React from 'react';
import Tooltip from '@mui/material/Tooltip';
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';

/**
 * HelpIcon — ícono de información al lado de un label: la explicación se ve al pasar el mouse
 * (o al tocarlo en mobile) y también es su texto para lectores de pantalla.
 *
 * Props:
 *   text — la explicación, corta (un renglón)
 */
export default function HelpIcon({ text }) {
  return (
    <Tooltip title={text} placement="top" arrow enterTouchDelay={0}>
      <InfoOutlinedIcon aria-label={text} sx={{ fontSize: 14, color: '#9ca3af', cursor: 'help', '&:hover': { color: '#4a7bc4' } }} />
    </Tooltip>
  );
}
