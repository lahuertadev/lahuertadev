import React from 'react';
import { fireEvent, render, screen, within } from '@testing-library/react';
import VideoDialog, { speedLabel } from '.';

const VIDEO = '/videos/novedades/facturar-remito.mp4';

test('speedLabel: x1, x1.25, x1.50, x1.75, x2', () => {
  expect([1, 1.25, 1.5, 1.75, 2].map(speedLabel)).toEqual(['x1', 'x1.25', 'x1.50', 'x1.75', 'x2']);
});

test('muestra el video con controles, sin sonido y en bucle', () => {
  render(<VideoDialog open onClose={jest.fn()} src={VIDEO} title="Facturar el remito" />);

  const dialog = screen.getByRole('dialog', { name: 'Facturar el remito' });
  const video = within(dialog).getByLabelText('Video del paso a paso: Facturar el remito');
  expect(video).toHaveAttribute('src', VIDEO);
  expect(video.controls).toBe(true);
  expect(video.muted).toBe(true);
  expect(video.loop).toBe(true);
});

test('sin velocidad controlada la maneja el diálogo', () => {
  render(<VideoDialog open onClose={jest.fn()} src={VIDEO} title="Video" />);

  fireEvent.click(screen.getByText('x1.75'));

  expect(screen.getByText('x1.75')).toHaveAttribute('aria-pressed', 'true');
  expect(screen.getByLabelText('Video del paso a paso: Video').playbackRate).toBe(1.75);
});

test('con velocidad controlada avisa el cambio', () => {
  const onSpeedChange = jest.fn();
  render(<VideoDialog open onClose={jest.fn()} src={VIDEO} title="Video" speed={1.5} onSpeedChange={onSpeedChange} />);

  expect(screen.getByText('x1.50')).toHaveAttribute('aria-pressed', 'true');
  fireEvent.click(screen.getByText('x2'));

  expect(onSpeedChange).toHaveBeenCalledWith(2);
});

test('"Cerrar video" llama a onClose', () => {
  const onClose = jest.fn();
  render(<VideoDialog open onClose={onClose} src={VIDEO} title="Video" />);

  fireEvent.click(screen.getByLabelText('Cerrar video'));

  expect(onClose).toHaveBeenCalled();
});
