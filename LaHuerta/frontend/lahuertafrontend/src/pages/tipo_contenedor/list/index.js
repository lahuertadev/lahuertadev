import React from 'react';
import Catalog, { descriptionField } from '../../../components/Catalog';
import { containerTypeUrl } from '../../../constants/urls';
import { EMPTY_REQUIREMENT_OPTIONS } from '../../../constants/containerTypes';

const DELETE_EFFECTS = ['Deja de aparecer para elegir en el formulario de productos y en Vacíos.'];
const DELETE_NOTE = 'No se puede eliminar si algún producto tiene el tipo de contenedor o si está cargado en un movimiento de vacíos.';

const FIELDS = [
  descriptionField({ placeholder: 'Ej: Cajón', maxLength: 10 }),
  { name: 'abreviacion', label: 'Abreviatura', placeholder: 'Ej: caj', maxLength: 5, requiredMessage: 'Escribí la abreviatura.' },
  { name: 'requiere_vacio', label: 'Lleva vacío', type: 'switch', options: EMPTY_REQUIREMENT_OPTIONS, defaultValue: true },
];

const ContainerTypeList = () => (
  <Catalog
    url={containerTypeUrl}
    title="Tipos de contenedor"
    itemLabel="tipo de contenedor"
    newLabel="Nuevo tipo de contenedor"
    subtitle="Los envases en que vienen los productos y si se devuelven al proveedor como vacío."
    breadcrumbKey="/container-type"
    fields={FIELDS}
    deleteEffects={DELETE_EFFECTS}
    deleteNote={DELETE_NOTE}
  />
);

export default ContainerTypeList;
