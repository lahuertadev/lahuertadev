import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import ProductAutocomplete, { filterProducts } from '.';

const PRODUCTS = [
  { id: 1, descripcion: 'Papa' },
  { id: 2, descripcion: 'Papa Andina' },
  { id: 3, descripcion: 'Limón' },
];

const names = (inputValue) => filterProducts(PRODUCTS, { inputValue }).map((product) => product.descripcion);

describe('filterProducts', () => {
  test('sin texto devuelve todos', () => {
    expect(names('')).toEqual(['Papa', 'Papa Andina', 'Limón']);
  });

  test('busca por parte de la descripción sin distinguir mayúsculas ni acentos', () => {
    expect(names('PAP')).toEqual(['Papa', 'Papa Andina']);
    expect(names('andi')).toEqual(['Papa Andina']);
    expect(names('limon')).toEqual(['Limón']);
  });

  test('sin coincidencias devuelve vacío', () => {
    expect(names('Kiwi')).toEqual([]);
  });
});

test('al escribir filtra la lista y al elegir devuelve el producto', async () => {
  const onChange = jest.fn();
  render(<ProductAutocomplete products={PRODUCTS} value={null} onChange={onChange} />);

  const input = screen.getByPlaceholderText('Buscar producto...');
  input.focus();
  fireEvent.change(input, { target: { value: 'lim' } });

  await waitFor(() => expect(screen.getAllByRole('option').map((option) => option.textContent)).toEqual(['Limón']));
  fireEvent.click(screen.getByRole('option', { name: 'Limón' }));
  expect(onChange).toHaveBeenCalledWith(PRODUCTS[2]);
});

test('el producto elegido se ve en el campo', () => {
  render(<ProductAutocomplete products={PRODUCTS} value={PRODUCTS[1]} onChange={jest.fn()} />);

  expect(screen.getByPlaceholderText('Buscar producto...')).toHaveValue('Papa Andina');
});
