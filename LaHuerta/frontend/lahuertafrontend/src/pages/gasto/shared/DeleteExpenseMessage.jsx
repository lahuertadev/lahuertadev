import React from 'react';
import DeleteMessage from '../../../components/DeleteMessage';

// Texto del diálogo de eliminar un gasto. Lo usan el listado y el detalle.
// date y amount llegan ya formateados.
const DeleteExpenseMessage = ({ expenseType, date, amount }) => (
  <DeleteMessage
    summary={(
      <>
        Vas a eliminar el gasto de <strong>{expenseType}</strong> del {date} por <strong>{amount}</strong>. No se puede deshacer.
      </>
    )}
  />
);

export default DeleteExpenseMessage;
