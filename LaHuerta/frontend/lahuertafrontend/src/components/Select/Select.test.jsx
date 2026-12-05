import React from 'react';
import { render, screen } from '@testing-library/react';
import BasicSelect from '.';

const OPTIONS = [{ name: 'Bulto', value: 1 }, { name: 'Unidad', value: 2 }];

test('sin opción elegida, el placeholder se ve en gris', () => {
  render(<BasicSelect name="tipo" value={null} options={OPTIONS} onChange={jest.fn()} placeholder="Elegir" />);

  expect(screen.getByRole('combobox')).toHaveClass('text-on-surface-muted');
  expect(screen.getByRole('combobox')).toHaveDisplayValue('Elegir');
});

test('con una opción elegida, el texto se ve normal', () => {
  render(<BasicSelect name="tipo" value={OPTIONS[1]} options={OPTIONS} onChange={jest.fn()} placeholder="Elegir" />);

  expect(screen.getByRole('combobox')).toHaveClass('text-on-surface');
  expect(screen.getByRole('combobox')).not.toHaveClass('text-on-surface-muted');
});
