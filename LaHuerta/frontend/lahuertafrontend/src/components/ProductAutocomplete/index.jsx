import React from 'react';
import Autocomplete from '@mui/material/Autocomplete';
import TextField from '@mui/material/TextField';
import { normalizeText } from '../../utils/text';
import { autocompleteSx } from '../ClientAutocomplete/autocompleteSx';

/** Filtra productos por parte de la descripción, sin distinguir mayúsculas ni acentos. */
export const filterProducts = (options, { inputValue }) => {
  const term = normalizeText(inputValue).trim();
  if (!term) return options;
  return options.filter((product) => normalizeText(product.descripcion).includes(term));
};

/**
 * ProductAutocomplete — selector de producto con búsqueda: se escribe y filtra la lista completa,
 * como el de clientes (ClientAutocomplete) y el de proveedores (SupplierAutocomplete). Lo usan las
 * filas de productos de Compras (carga simple y masiva).
 *
 * Props:
 *   products — productos como los devuelve la API ({ id, descripcion, ... })
 *   value    — el producto elegido (objeto de `products`) o null
 *   onChange — (product | null) => void
 *   hasError — marca el campo en rojo
 *   id       — id del input, para el htmlFor del label
 */
export default function ProductAutocomplete({ products, value, onChange, hasError = false, id }) {
  return (
    <Autocomplete
      id={id}
      options={products}
      value={value}
      onChange={(_, product) => onChange(product)}
      filterOptions={filterProducts}
      getOptionLabel={(product) => product.descripcion}
      isOptionEqualToValue={(option, selected) => option.id === selected.id}
      noOptionsText="No se encontraron productos"
      size="small"
      renderOption={(props, product) => (
        <li {...props} key={product.id}>
          <span className="text-sm">{product.descripcion}</span>
        </li>
      )}
      renderInput={(params) => (
        <TextField
          {...params}
          placeholder="Buscar producto..."
          size="small"
          sx={autocompleteSx(hasError, false)}
        />
      )}
    />
  );
}
