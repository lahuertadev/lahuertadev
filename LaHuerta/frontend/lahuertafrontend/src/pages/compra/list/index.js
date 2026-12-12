import axios from 'axios';
import BlockIcon from '@mui/icons-material/Block';
import { buyUrl } from '../../../constants/urls';
import { columns } from '../../../constants/grid/Compra';
import { BUY_LIST_TABS, BUY_STATES, CANCEL_BUY_REASON, isCancelledBuy } from '../../../constants/buy';
import { formatCurrency } from '../../../utils/currency';
import { formatDate } from '../../../utils/date';
import { formatDocumentNumber } from '../../../utils/documentNumber';
import GenericList from '../../../components/List';
import CancelBuyMessage from '../shared/CancelBuyMessage';
import { useNavigate } from 'react-router-dom';

const mapBuyData = (data) =>
  data.map((buy) => ({
    id: buy.id,
    number: formatDocumentNumber(buy.id),
    date: formatDate(buy.fecha),
    supplier: buy.proveedor.nombre,
    senia: formatCurrency(buy.senia),
    amount: formatCurrency(buy.importe),
    // Una compra anulada muestra "Anulada" en lugar de su estado de pago.
    paymentStatus: isCancelledBuy(buy) ? BUY_STATES.CANCELLED : buy.payment_status,
    outstandingBalance: formatCurrency(buy.outstanding_balance),
    // Compra anulada: queda como registro, sin editar ni volver a anular.
    isCancelled: isCancelledBuy(buy),
    // Para el diálogo de anular.
    buy,
  }));

const data = {
  title: 'Compras',
  subtitle: 'Compras a proveedores, con sus productos, seña y estado de pago.',
  fetchUrl: {
    baseUrl: buyUrl,
    createUrl: '/buy/create',
    editUrl: '/buy/edit',
    detailUrl: '/buy/detail',
  },
  columns: columns,
  mapData: mapBuyData,
  filtersConfig: [
    // Busca por puesto (un número) o por nombre del proveedor, como en Pagos de Compras.
    { label: 'Proveedor (puesto o nombre)', name: 'supplier', type: 'text' },
    { label: 'Importe mín.', name: 'importe_min',  type: 'amount' },
    { label: 'Importe máx.', name: 'importe_max',  type: 'amount' },
    { label: 'Fecha desde',  name: 'fecha_desde',  type: 'date'   },
    { label: 'Fecha hasta',  name: 'fecha_hasta',  type: 'date'   },
  ],
  newLabelText: 'Nueva compra',
  // Solapas Vigentes / Por pagar / Abonadas / Anuladas debajo del título.
  tabs: BUY_LIST_TABS,
  multiSelect: false,
  // Una compra no se elimina: se anula (borrado lógico), con un motivo, y queda como registro (DEV-159).
  deleteLabel: 'Anular',
  deleteIcon: BlockIcon,
  deleteDialogTitle: 'Anular compra',
  deleteMessage: (row) => <CancelBuyMessage buy={row.buy} />,
  deleteConfirmLabel: 'Anular compra',
  deleteReason: CANCEL_BUY_REASON,
  deleteRequest: (id, reason) => axios.post(`${buyUrl}${id}/cancel/`, { motivo: reason }),
  deleteSuccessMessage: () => 'La compra se anuló correctamente.',
  canEdit: (row) => !row.isCancelled,
  canDelete: (row) => !row.isCancelled,
  editDisabledReason: 'La compra está anulada: no se puede editar',
  deleteDisabledReason: 'La compra ya está anulada',
  // Detalle, Editar y Anular en una sola columna "Acción" (como Pagos de Compras), para dejarle más lugar a los datos.
  groupActions: true,
};

const BuyList = () => {
  const navigate = useNavigate();
  return (
    <GenericList
      data={data}
      onAdd={() => navigate('/buy/create')}
    />
  );
};

export default BuyList;
