import React from 'react';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios from 'axios';
import NewsHistory from './NewsHistory';

jest.mock('axios', () => ({ get: jest.fn() }));

const makeNews = (id, overrides = {}) => ({
  id,
  titulo: `Novedad ${id}`,
  descripcion: `Descripción ${id}`,
  fecha_publicacion: '2026-12-27',
  vigente_hasta: '2027-01-26',
  pantalla_nombre: 'Facturación',
  pantalla_url: '/bill/',
  video: null,
  seen: true,
  is_current: false,
  ...overrides,
});

// jsdom no implementa matchMedia (lo usa useSpotlight de SpotlightButton).
beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
});

const renderHistory = async (news) => {
  axios.get.mockResolvedValue({ data: news });
  render(<MemoryRouter><NewsHistory /></MemoryRouter>);
  await screen.findByText('Novedad 1');
};

// DEV-166: el video se puede volver a ver después de "Entendido" o cuando la novedad venció.
test('una novedad vista y vencida con video ofrece "Ver video" y lo abre en grande', async () => {
  await renderHistory([makeNews(1, { video: '/videos/novedades/facturar-remito.mp4' }), makeNews(2)]);

  expect(screen.getAllByText('Ver video')).toHaveLength(1);

  fireEvent.click(screen.getByLabelText('Ver video: Novedad 1'));

  const dialog = screen.getByRole('dialog', { name: 'Novedad 1' });
  expect(within(dialog).getByLabelText('Video del paso a paso: Novedad 1'))
    .toHaveAttribute('src', '/videos/novedades/facturar-remito.mp4');
});

test('sin video no muestra "Ver video" y sigue mostrando "Ir a"', async () => {
  await renderHistory([makeNews(1)]);

  expect(screen.queryByText('Ver video')).not.toBeInTheDocument();
  expect(screen.getByText('Ir a Facturación')).toBeInTheDocument();
});
