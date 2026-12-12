import React from 'react';
import ContactsOutlinedIcon from '@mui/icons-material/ContactsOutlined';
import DeleteMessage from '../../../components/DeleteMessage';

const iconSx = { fontSize: 16 };

// Qué pasa al eliminar un proveedor y cuándo no se puede. Lo usan el listado y el detalle.
export const DELETE_SUPPLIER_EFFECTS = [
  { icon: <ContactsOutlinedIcon sx={iconSx} />, text: 'Se eliminan sus contactos.' },
];
export const DELETE_SUPPLIER_NOTE = 'No se puede eliminar si tiene compras, pagos o movimientos de vacíos.';

const DeleteSupplierMessage = ({ name, stall }) => (
  <DeleteMessage
    summary={(
      <>
        Vas a eliminar al proveedor <strong>{name}</strong>{stall ? ` (Puesto ${stall})` : ''}. No se puede deshacer.
      </>
    )}
    effects={DELETE_SUPPLIER_EFFECTS}
    note={DELETE_SUPPLIER_NOTE}
  />
);

export default DeleteSupplierMessage;
