import { clientUrl } from '../../../constants/urls';
import { columns } from '../../../constants/grid/Client';
import { formatCuit } from '../../../utils/cuit';
import { formatCurrency } from '../../../utils/currency';
import { formatDate } from '../../../utils/date';
import { getMainPhone } from '../../../utils/phone';
import { formatShortAddress } from '../../../utils/address';
import GenericList from '../../../components/List';
import { useNavigate } from 'react-router-dom';

const mapClientData = (data) => {
  const list = Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [];
  
  return list.map(client => ({
      id: client.id,
      cuit: formatCuit(client.cuit),
      businessName: client.razon_social,
      checkingAccount: formatCurrency(client.cuenta_corriente),
      address: formatShortAddress(client.direccion),
      ivaCondition: client.condicion_IVA.descripcion,
      phone: getMainPhone(client.contactos),
      salesStartDate: formatDate(client.fecha_inicio_ventas),
      fantasyName: client.nombre_fantasia || client.razon_social,
      state: client.estado ? 'Activo' : 'Inactivo'
  }));
};

const data = {
  title: 'Clientes',
  subtitle: 'Gestioná los datos, la lista de precios y la cuenta corriente de cada cliente.',
  deleteSuccessMessage: (count) =>
    count === 1 ? 'El cliente se eliminó correctamente.' : `Se eliminaron ${count} clientes correctamente.`,
  fetchUrl: {
    baseUrl: clientUrl,
    createUrl: '/client/create',
    editUrl: '/client/edit',
    detailUrl: '/client/detail',
  },
  columns: columns,
  mapData: mapClientData,
  filtersConfig: [
    { 
      label: 'CUIT',
      name: 'cuit',
      type: 'text',
      validation: {
        regex: /^\d{1,11}$/, 
        errorMessage: 'El CUIT debe ser un número de hasta 11 dígitos sin caracteres especiales',
      },
    },
    { label: 'Razón Social o nombre fantasía', name: 'searchQuery', type :'text' },
    { label: 'Dirección', name: 'address', type: 'text' },
  ],
  newLabelText: 'Nuevo cliente',
  // Detalle, Editar y Eliminar en una sola columna "Acción" (como Pagos de Clientes).
  groupActions: true,
  // Solapas Activos / Inactivos debajo del título (parámetro state del backend), como en Pagos de Clientes.
  tabs: {
    param: 'state',
    ariaLabel: 'Estado de los clientes',
    options: [
      { label: 'Activos', value: 'ACTIVO' },
      { label: 'Inactivos', value: 'INACTIVO', tone: 'danger' },
    ],
  },
};

const ClientsList = () => {
  const navigate = useNavigate();

  const handleAddClient = () => {
    navigate('/client/create');
  };

  return (
    <GenericList
      data = {data}  
      onAdd={handleAddClient}         
    />
  );
};

export default ClientsList;
