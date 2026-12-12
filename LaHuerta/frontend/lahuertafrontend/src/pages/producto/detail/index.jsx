import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import useMediaQuery from '@mui/material/useMediaQuery';
import { productUrl } from '../../../constants/urls';
import AlertDialog from '../../../components/DialogAlert';
import Inventory2Icon from '@mui/icons-material/Inventory2Outlined';
import StraightenIcon from '@mui/icons-material/StraightenOutlined';
import BackButton from '../../../components/BackButton';
import PageHeader from '../../../components/PageHeader';
import DeleteButton from '../../../components/DeleteButton';
import EditButton from '../../../components/EditButton';
import { useToast } from '../../../context/ToastContext';
import { extractErrorMessage } from '../../../utils/errors';
import DeleteProductMessage from '../shared/DeleteProductMessage';
import DetailSection, { DetailField } from '../../../components/DetailSection';


const ProductDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const isMobile = useMediaQuery('(max-width:600px)');
  const [product, setProduct] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const { showToast } = useToast();

  // Si el backend no deja eliminarlo (está en una lista de precios, una factura o una compra), el motivo va en un toast.
  const handleDelete = async () => {
    try {
      await axios.delete(`${productUrl}${id}/`);
      showToast('El producto se eliminó correctamente.');
      navigate('/product');
    } catch (err) {
      console.error('Error eliminando producto:', err);
      setConfirmOpen(false);
      showToast(extractErrorMessage(err, 'No se pudo eliminar el producto.'), { variant: 'error' });
    }
  };

  useEffect(() => {
    const fetchProduct = async () => {
      try {
        const response = await axios.get(`${productUrl}${id}/`);
        setProduct(response.data);
      } catch (err) {
        console.error('Error cargando producto:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    if (id) fetchProduct();
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-12 h-12 border-4 border-t-4 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (error || !product) {
    return (
      <div className="w-full max-w-5xl mx-auto space-y-8 pb-12">
        <p className="text-sm text-red-500">Error al cargar el producto.</p>
        <BackButton onClick={() => navigate('/product')} label="Volver al listado" />
      </div>
    );
  }

  const measurementType = product.tipo_unidad?.tipo_medicion;

  const commercialField =
    measurementType === 'PESO'
      ? { label: 'Peso Aproximado', value: product.peso_aproximado != null ? `${product.peso_aproximado} kg` : null }
      : measurementType === 'CANTIDAD'
        ? { label: 'Cantidad por Bulto', value: product.cantidad_por_bulto }
        : null;

  return (
    <div className="w-full max-w-5xl mx-auto space-y-8 pb-12">

      <PageHeader
        breadcrumbs={[
          { label: 'Inicio', path: '/' },
          { label: 'Productos', path: '/product' },
          { label: product.descripcion },
        ]}
        onBack={() => navigate('/product')}
      />

      {/* 1. Información General */}
      <DetailSection icon={<Inventory2Icon sx={{ fontSize: 20 }} />} title="Información General">
        <DetailField label="Producto" value={product.descripcion} />
        <DetailField label="Categoría" value={product.categoria?.descripcion} />
      </DetailSection>

      {/* 2. Presentación y Medidas */}
      <DetailSection icon={<StraightenIcon sx={{ fontSize: 20 }} />} title="Presentación y Medidas">
        <DetailField label="Tipo de Contenedor" value={product.tipo_contenedor?.descripcion} />
        <DetailField label="Tipo de Unidad" value={product.tipo_unidad?.descripcion} />
        {commercialField && <DetailField label={commercialField.label} value={commercialField.value} />}
      </DetailSection>

      {/* Acciones. En desktop: solo Editar (Volver va arriba; Eliminar está en la columna Acción del
          listado). En mobile el listado no tiene esa columna, así que acá van Eliminar, Editar y Volver. */}
      <div className="flex flex-col-reverse gap-3 pt-6 border-t border-border-subtle sm:flex-row sm:justify-end sm:gap-4">
        <div className="sm:hidden">
          <BackButton onClick={() => navigate('/product')} className="w-full px-6 py-2.5 text-sm" />
        </div>
        {isMobile && (
          <DeleteButton onClick={() => setConfirmOpen(true)} />
        )}
        <EditButton onClick={() => navigate(`/product/edit/${id}`)} label="Editar producto" />
      </div>

      <AlertDialog
        open={confirmOpen}
        title="Eliminar producto"
        message={<DeleteProductMessage name={product?.descripcion} />}
        confirmLabel="Eliminar producto"
        onConfirm={handleDelete}
        onCancel={() => setConfirmOpen(false)}
      />

    </div>
  );
};

export default ProductDetail;
