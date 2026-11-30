import React from 'react';
import NumbersIcon from '@mui/icons-material/Numbers';
import ScaleOutlinedIcon from '@mui/icons-material/ScaleOutlined';
import { BADGE_COLORS } from './badgeColors';

// Tipo de medición de un tipo de unidad: define si el producto se carga por peso o por cantidad.
// Cada opción es la etiqueta que muestra su tarjeta en el catálogo.
export const MEASUREMENT_TYPE_OPTIONS = [
  { value: 'CANTIDAD', label: 'Cantidad', color: BADGE_COLORS.blue, icon: <NumbersIcon sx={{ fontSize: 14 }} /> },
  { value: 'PESO', label: 'Peso', color: BADGE_COLORS.teal, icon: <ScaleOutlinedIcon sx={{ fontSize: 14 }} /> },
];
