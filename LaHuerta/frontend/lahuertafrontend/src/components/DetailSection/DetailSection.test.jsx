import React from 'react';
import { render, screen } from '@testing-library/react';
import DetailSection, { DetailField } from './index';

test('muestra el título y los datos de la sección', () => {
  render(
    <DetailSection title="Datos de la Compra">
      <DetailField label="Proveedor" value="Ricardo" />
    </DetailSection>
  );

  expect(screen.getByRole('heading', { name: 'Datos de la Compra' })).toBeInTheDocument();
  expect(screen.getByText('Proveedor')).toBeInTheDocument();
  expect(screen.getByText('Ricardo')).toBeInTheDocument();
});

test('un dato vacío se muestra con guion', () => {
  render(<DetailField label="Nave" value={null} />);

  expect(screen.getByText('—')).toBeInTheDocument();
});

test('con tooltip muestra el ícono de información con la explicación', () => {
  render(<DetailSection title="Pago Asociado" tooltip="Pago de compra al que se endosó este cheque" />);

  expect(screen.getByLabelText('Pago de compra al que se endosó este cheque')).toBeInTheDocument();
});

test('la grilla usa las columnas pedidas y, si no se pasan, tres', () => {
  const { container, rerender } = render(<DetailSection title="Productos" cols={1} />);
  expect(container.querySelector('.md\\:grid-cols-1')).not.toBeNull();

  rerender(<DetailSection title="Productos" />);
  expect(container.querySelector('.md\\:grid-cols-3')).not.toBeNull();
});

test('danger pone el borde en rojo', () => {
  const { container } = render(<DetailSection title="Anulación" danger />);

  expect(container.querySelector('.border-red-500\\/40')).not.toBeNull();
});
