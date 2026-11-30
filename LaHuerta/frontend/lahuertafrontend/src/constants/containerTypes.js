import React from 'react';
import UndoIcon from '@mui/icons-material/Undo';
import BlockIcon from '@mui/icons-material/Block';
import { BADGE_COLORS } from './badgeColors';

// "Lleva vacío" de un tipo de contenedor: si se devuelve al proveedor (solo esos se cargan en Vacíos) o no.
// Cada opción es la etiqueta que muestra su tarjeta en el catálogo.
export const EMPTY_REQUIREMENT_OPTIONS = [
  { value: true, label: 'Lleva vacío', color: BADGE_COLORS.blue, icon: <UndoIcon sx={{ fontSize: 14 }} /> },
  { value: false, label: 'Sin vacío', color: BADGE_COLORS.gray, icon: <BlockIcon sx={{ fontSize: 13 }} /> },
];
