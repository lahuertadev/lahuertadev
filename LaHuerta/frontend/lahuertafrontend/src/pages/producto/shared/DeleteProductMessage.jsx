import React from 'react';
import DeleteMessage from '../../../components/DeleteMessage';

// Qué pasa al eliminar un producto y cuándo no se puede. Lo usan el listado y el detalle.
export const DELETE_PRODUCT_EFFECTS = ['Deja de aparecer para elegir en facturas, compras y listas de precios.'];
export const DELETE_PRODUCT_NOTE = 'No se puede eliminar si está en una lista de precios, una factura o una compra.';

const DeleteProductMessage = ({ name }) => (
  <DeleteMessage
    summary={<>Vas a eliminar el producto <strong>{name}</strong>. No se puede deshacer.</>}
    effects={DELETE_PRODUCT_EFFECTS}
    note={DELETE_PRODUCT_NOTE}
  />
);

export default DeleteProductMessage;
