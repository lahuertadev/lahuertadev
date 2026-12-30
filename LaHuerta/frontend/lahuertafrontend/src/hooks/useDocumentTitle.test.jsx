import React from 'react';
import { render } from '@testing-library/react';
import { useDocumentTitle } from './useDocumentTitle';

const View = ({ title }) => {
  useDocumentTitle(title);
  return null;
};

beforeEach(() => {
  document.title = 'La Huerta';
});

test('pone el título mientras la pantalla está abierta y lo restaura al salir', () => {
  const { unmount } = render(<View title="Remito Kona 30-12-26" />);
  expect(document.title).toBe('Remito Kona 30-12-26');

  unmount();
  expect(document.title).toBe('La Huerta');
});

test('sin título no cambia el de la pestaña', () => {
  render(<View title={null} />);

  expect(document.title).toBe('La Huerta');
});
