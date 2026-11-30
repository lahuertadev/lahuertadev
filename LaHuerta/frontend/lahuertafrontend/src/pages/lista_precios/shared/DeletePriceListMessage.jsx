import React from 'react';
import DeleteMessage from '../../../components/DeleteMessage';

// Qué pasa al eliminar una lista de precios y cuándo no se puede.
export const DELETE_PRICE_LIST_EFFECTS = ['Se eliminan todos los precios cargados en la lista.'];
export const DELETE_PRICE_LIST_NOTE = 'No se puede eliminar si está asignada a algún cliente: primero hay que asignarle otra lista.';

const DeletePriceListMessage = ({ name }) => (
  <DeleteMessage
    summary={<>Vas a eliminar la lista de precios <strong>{name}</strong>. No se puede deshacer.</>}
    effects={DELETE_PRICE_LIST_EFFECTS}
    note={DELETE_PRICE_LIST_NOTE}
  />
);

export default DeletePriceListMessage;
