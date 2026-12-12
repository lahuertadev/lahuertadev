import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import useMediaQuery from '@mui/material/useMediaQuery';
import { expenseUrl } from '../../../constants/urls';
import { HOME, FINANZAS } from '../../../constants/breadcrumbs';
import { formatCurrency } from '../../../utils/currency';
import { formatDate } from '../../../utils/date';
import AlertDialog from '../../../components/DialogAlert';
import PaidOutlinedIcon from '@mui/icons-material/PaidOutlined';
import BackButton from '../../../components/BackButton';
import PageHeader from '../../../components/PageHeader';
import DeleteButton from '../../../components/DeleteButton';
import EditButton from '../../../components/EditButton';
import { useToast } from '../../../context/ToastContext';
import { extractErrorMessage } from '../../../utils/errors';
import DeleteExpenseMessage from '../shared/DeleteExpenseMessage';
import DetailSection, { DetailField } from '../../../components/DetailSection';


const ExpenseDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const isMobile = useMediaQuery('(max-width:600px)');
  const [expense, setExpense] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const { showToast } = useToast();

  const handleDelete = async () => {
    try {
      await axios.delete(`${expenseUrl}${id}/`);
      showToast('El gasto se eliminó correctamente.');
      navigate('/expense');
    } catch (err) {
      console.error('Error eliminando gasto:', err);
      setConfirmOpen(false);
      showToast(extractErrorMessage(err, 'No se pudo eliminar el gasto.'), { variant: 'error' });
    }
  };

  useEffect(() => {
    const fetchExpense = async () => {
      try {
        const response = await axios.get(`${expenseUrl}${id}/`);
        setExpense(response.data);
      } catch (err) {
        console.error('Error cargando gasto:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    if (id) fetchExpense();
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-12 h-12 border-4 border-t-4 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (error || !expense) {
    return (
      <div className="w-full max-w-5xl mx-auto space-y-8 pb-12">
        <p className="text-sm text-red-500">Error al cargar el gasto.</p>
        <BackButton onClick={() => navigate('/expense')} label="Volver al listado" />
      </div>
    );
  }

  return (
    <div className="w-full max-w-5xl mx-auto space-y-8 pb-12">

      <PageHeader
        breadcrumbs={[
          HOME,
          FINANZAS,
          { label: 'Gastos', path: '/expense' },
          { label: formatDate(expense.fecha) },
        ]}
        onBack={() => navigate('/expense')}
      />

      {/* Datos del Gasto */}
      <DetailSection icon={<PaidOutlinedIcon sx={{ fontSize: 20 }} />} title="Datos del Gasto">
        <DetailField label="Fecha" value={formatDate(expense.fecha)} />
        <DetailField label="Importe" value={formatCurrency(expense.importe)} />
        <DetailField label="Tipo de Gasto" value={expense.tipo_gasto?.descripcion} />
      </DetailSection>

      {/* Acciones. En desktop: solo Editar (Volver va arriba; Eliminar está en la columna Acción del
          listado). En mobile el listado no tiene esa columna, así que acá van Eliminar, Editar y Volver. */}
      <div className="flex flex-col-reverse gap-3 pt-6 border-t border-border-subtle sm:flex-row sm:justify-end sm:gap-4">
        <div className="sm:hidden">
          <BackButton onClick={() => navigate('/expense')} className="w-full px-6 py-2.5 text-sm" />
        </div>
        {isMobile && (
          <DeleteButton onClick={() => setConfirmOpen(true)} />
        )}
        <EditButton onClick={() => navigate(`/expense/edit/${id}`)} label="Editar gasto" />
      </div>

      <AlertDialog
        open={confirmOpen}
        title="Eliminar gasto"
        message={(
          <DeleteExpenseMessage
            expenseType={expense.tipo_gasto?.descripcion}
            date={formatDate(expense.fecha)}
            amount={formatCurrency(expense.importe)}
          />
        )}
        confirmLabel="Eliminar gasto"
        onConfirm={handleDelete}
        onCancel={() => setConfirmOpen(false)}
      />

    </div>
  );
};

export default ExpenseDetail;
