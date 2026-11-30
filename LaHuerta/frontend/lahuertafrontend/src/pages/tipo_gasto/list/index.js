import React from 'react';
import Catalog, { descriptionField } from '../../../components/Catalog';
import { expenseTypeUrl } from '../../../constants/urls';

const DELETE_EFFECTS = ['Deja de aparecer para elegir en el formulario de gastos.'];
const DELETE_NOTE = 'No se puede eliminar si tiene gastos cargados: primero hay que cambiarles el tipo a esos gastos.';

const FIELDS = [descriptionField({ placeholder: 'Ej: Fletes', maxLength: 50 })];

const ExpenseTypeList = () => (
  <Catalog
    url={expenseTypeUrl}
    title="Tipos de gasto"
    itemLabel="tipo de gasto"
    newLabel="Nuevo tipo de gasto"
    subtitle="Los tipos en que se clasifican los gastos."
    breadcrumbKey="/expense-type"
    fields={FIELDS}
    deleteEffects={DELETE_EFFECTS}
    deleteNote={DELETE_NOTE}
    groupSystem
  />
);

export default ExpenseTypeList;
