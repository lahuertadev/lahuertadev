import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { RoleSelect, StatusSelect } from './UserSelects';

test('cambiar el rol avisa el rol elegido', () => {
  const onChange = jest.fn();
  render(<RoleSelect role="employee" onChange={onChange} />);

  fireEvent.change(screen.getByLabelText('Rol'), { target: { value: 'administrator' } });

  expect(onChange).toHaveBeenCalledWith('administrator');
});

test('el rol de un Socio y uno de solo lectura se muestran sin select', () => {
  const { rerender } = render(<RoleSelect role="superuser" onChange={jest.fn()} />);
  expect(screen.queryByLabelText('Rol')).toBeNull();
  expect(screen.getByText('Socio')).toBeInTheDocument();

  rerender(<RoleSelect role="employee" onChange={jest.fn()} readOnly />);
  expect(screen.queryByLabelText('Rol')).toBeNull();
  expect(screen.getByText('Empleado')).toBeInTheDocument();
});

test('cambiar el estado avisa si queda activo', () => {
  const onChange = jest.fn();
  render(<StatusSelect isActive={false} isPending onChange={onChange} />);

  expect(screen.getByText('Pendiente')).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText('Estado'), { target: { value: 'true' } });

  expect(onChange).toHaveBeenCalledWith(true);
});

test('el toque en el select no llega a la fila de la grilla (que en mobile abre el detalle)', () => {
  const onRowClick = jest.fn();
  render(
    <div onClick={onRowClick}>
      <RoleSelect role="employee" onChange={jest.fn()} />
      <StatusSelect isActive onChange={jest.fn()} />
    </div>,
  );

  fireEvent.click(screen.getByLabelText('Rol'));
  fireEvent.click(screen.getByLabelText('Estado'));

  expect(onRowClick).not.toHaveBeenCalled();
});

test('mientras hay un cambio en curso el select queda deshabilitado', () => {
  render(<RoleSelect role="employee" onChange={jest.fn()} busy />);

  expect(screen.getByLabelText('Rol')).toBeDisabled();
});
