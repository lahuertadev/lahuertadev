import { expenseUrl, expenseDeleteUrl } from '../../../constants/urls';
import { columns } from '../../../constants/grid/Expense';
import { formatCurrency } from '../../../utils/currency';
import { formatDate } from '../../../utils/date';
import GenericList from '../../../components/List';
import { useNavigate } from 'react-router-dom';
import DeleteExpenseMessage from '../shared/DeleteExpenseMessage';

const mapExpenseData = (data) => {
  return data.map(expense => ({
    id: expense.id,
    date: formatDate(expense.fecha),
    amount: formatCurrency(expense.importe),
    expenseTypeDescription: expense.tipo_gasto.descripcion,
    expenseTypeId: expense.tipo_gasto.id
  }));
};

const data = {
  title: 'Gastos',
  deleteDialogTitle: 'Eliminar gasto',
  deleteMessage: (row) => <DeleteExpenseMessage expenseType={row.expenseTypeDescription} date={row.date} amount={row.amount} />,
  deleteConfirmLabel: 'Eliminar gasto',
  deleteSuccessMessage: (count) =>
    count === 1 ? 'El gasto se eliminó correctamente.' : `Se eliminaron ${count} gastos correctamente.`,
  fetchUrl: {
    baseUrl : expenseUrl,
    createUrl : '/expense/create',
    editUrl: '/expense/edit',
    detailUrl: '/expense/detail',
  },
  columns: columns,
  mapData: mapExpenseData,
  filtersConfig: [
    { label: 'Fecha', name: 'date', type:'date'},
    { label: 'Importe', name: 'amount', type:'number'},
    { label: 'Tipo de gasto', name: 'expense_type', type:'text'}
  ],
  newLabelText: 'Nuevo gasto',
  // Detalle, Editar y Eliminar en una sola columna "Acción" (como Productos), para dejarle más lugar a los datos.
  groupActions: true,
};

const ExpensesList = () => {
  const navigate = useNavigate();

  const handleAddExpense = () => {
    navigate('/expense/create');
  };

  return (
    <GenericList
      data = {data}  
      onAdd={handleAddExpense}         
    />
  );
};

export default ExpensesList;
