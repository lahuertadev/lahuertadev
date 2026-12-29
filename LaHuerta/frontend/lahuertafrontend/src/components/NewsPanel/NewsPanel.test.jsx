import React from 'react';
import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import NewsPanel from '.';

const mockNavigate = jest.fn();
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useNavigate: () => mockNavigate,
}));

const makeNews = (id, overrides = {}) => ({
  id,
  titulo: `Novedad ${id}`,
  descripcion: `Descripción ${id}`,
  fecha_publicacion: '2026-10-26',
  pantalla_nombre: 'Facturación',
  pantalla_url: '/bill/',
  ...overrides,
});

const renderPanel = (props) => render(
  <MemoryRouter>
    <NewsPanel historyUrl="/news" onDismiss={jest.fn().mockResolvedValue()} {...props} />
  </MemoryRouter>,
);

// jsdom no implementa matchMedia (lo usa useSpotlight de SpotlightButton).
beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
});

beforeEach(() => {
  mockNavigate.mockClear();
  jest.useFakeTimers();
});

afterEach(() => jest.useRealTimers());

// Los textos entran palabra por palabra (un span por palabra): se busca el párrafo completo.
const paragraph = (text) => (_, element) => element.tagName === 'P' && element.textContent === text;

// Espera a que termine el desenfoque de salida antes de mostrar la siguiente novedad.
const finishTransition = async () => {
  await act(async () => { jest.runAllTimers(); });
};

test('no se muestra si no hay novedades', () => {
  const { container } = renderPanel({ news: [] });
  expect(container).toBeEmptyDOMElement();
});

test('muestra como máximo 3 novedades', () => {
  renderPanel({ news: [makeNews(1), makeNews(2), makeNews(3), makeNews(4)] });

  expect(screen.getByText('1 de 3')).toBeInTheDocument();
  expect(screen.queryByText(paragraph('Novedad 4'))).not.toBeInTheDocument();
});

test('con una sola novedad no muestra flechas ni contador', () => {
  renderPanel({ news: [makeNews(1)] });

  expect(screen.getByText(paragraph('Novedad 1'))).toBeInTheDocument();
  expect(screen.queryByLabelText('Novedad siguiente')).not.toBeInTheDocument();
  expect(screen.queryByText('1 de 1')).not.toBeInTheDocument();
});

test('las flechas cambian de novedad y vuelven a la primera al final', async () => {
  renderPanel({ news: [makeNews(1), makeNews(2)] });

  fireEvent.click(screen.getByLabelText('Novedad siguiente'));
  await finishTransition();
  expect(screen.getByText('2 de 2')).toBeInTheDocument();
  expect(screen.getByText(paragraph('Novedad 2'))).toBeInTheDocument();

  fireEvent.click(screen.getByLabelText('Novedad siguiente'));
  await finishTransition();
  expect(screen.getByText('1 de 2')).toBeInTheDocument();

  fireEvent.click(screen.getByLabelText('Novedad anterior'));
  await finishTransition();
  expect(screen.getByText('2 de 2')).toBeInTheDocument();
});

test('muestra una sola novedad a la vez', () => {
  renderPanel({ news: [makeNews(1), makeNews(2)] });

  expect(screen.getByText(paragraph('Novedad 1'))).toBeInTheDocument();
  expect(screen.queryByText(paragraph('Novedad 2'))).not.toBeInTheDocument();
});

test('al terminar la barra de progreso pasa sola a la siguiente', async () => {
  const { container } = renderPanel({ news: [makeNews(1), makeNews(2)] });

  fireEvent.animationEnd(container.querySelector('[aria-current="true"] span'));
  await finishTransition();

  expect(screen.getByText('2 de 2')).toBeInTheDocument();
});

test('"Entendido" llama a onDismiss con la novedad', async () => {
  const onDismiss = jest.fn().mockResolvedValue();
  const news = [makeNews(1), makeNews(2)];
  renderPanel({ news, onDismiss });

  fireEvent.click(screen.getByText('Entendido'));
  await finishTransition();

  expect(onDismiss).toHaveBeenCalledWith(news[0]);
});

test('"Ir a" navega a la pantalla de la novedad', () => {
  renderPanel({ news: [makeNews(1)] });

  fireEvent.click(screen.getByText('Ir a Facturación'));

  expect(mockNavigate).toHaveBeenCalledWith('/bill/');
});

test('sin pantalla no muestra "Ir a"', () => {
  renderPanel({ news: [makeNews(1, { pantalla_nombre: null, pantalla_url: null })] });

  expect(screen.queryByText(/^Ir a/)).not.toBeInTheDocument();
});

test('"Ver todas las novedades" lleva al historial', () => {
  renderPanel({ news: [makeNews(1)] });

  fireEvent.click(screen.getAllByText('Ver todas las novedades')[0]);

  expect(mockNavigate).toHaveBeenCalledWith('/news');
});

test('con tutorial disponible muestra "Ver tutorial" y lo empieza', () => {
  const onStartTutorial = jest.fn();
  renderPanel({
    news: [makeNews(1, { tutorial_clave: 'client-without-price-list' })],
    canStartTutorial: (key) => key === 'client-without-price-list',
    onStartTutorial,
  });

  fireEvent.click(screen.getByText('Ver tutorial'));

  expect(onStartTutorial).toHaveBeenCalledWith('client-without-price-list');
});

test('no ofrece el tutorial si ya lo completó o no es para su rol', () => {
  renderPanel({
    news: [makeNews(1, { tutorial_clave: 'client-without-price-list' })],
    canStartTutorial: () => false,
    onStartTutorial: jest.fn(),
  });

  expect(screen.queryByText('Ver tutorial')).not.toBeInTheDocument();
});

test('sin tutorial_clave no muestra "Ver tutorial"', () => {
  renderPanel({ news: [makeNews(1)], canStartTutorial: () => true, onStartTutorial: jest.fn() });

  expect(screen.queryByText('Ver tutorial')).not.toBeInTheDocument();
});

// ------------------------- Video (DEV-166) ----------------------------
const VIDEO = '/videos/novedades/facturar-remito.mp4';
const videoOf = (title) => screen.getAllByLabelText(`Video del paso a paso: ${title}`)[0];
const progressBar = (container) => container.querySelector('[aria-current="true"] span');
// La clase de pausa por toque o por el video en grande (no la del hover, `group-hover/news:[…]`).
// Lleva "!" para ganarle a `motion-safe:animate-[…]`, que vuelve a poner el play-state en running.
const isPaused = (bar) => bar.className.split(' ').includes('![animation-play-state:paused]');

// jsdom no reproduce videos: la duración se define a mano antes de disparar loadedmetadata.
const loadVideo = (video, seconds) => {
  Object.defineProperty(video, 'duration', { value: seconds, configurable: true });
  fireEvent.loadedMetadata(video);
};

test('sin video no muestra el video', () => {
  renderPanel({ news: [makeNews(1)] });

  expect(screen.queryByLabelText(/Video del paso a paso/)).not.toBeInTheDocument();
  expect(screen.queryByLabelText('Ver video en grande')).not.toBeInTheDocument();
});

test('con video lo muestra en reproducción automática, sin sonido y en bucle', () => {
  renderPanel({ news: [makeNews(1, { video: VIDEO })] });

  const video = videoOf('Novedad 1');
  expect(video).toHaveAttribute('src', VIDEO);
  expect(video.muted).toBe(true);
  expect(video.loop).toBe(true);
  expect(video.autoplay).toBe(true);
  expect(video).toHaveAttribute('playsinline');
  expect(video.controls).toBe(false);
});

test('al cambiar de novedad cambia el video', async () => {
  renderPanel({ news: [makeNews(1, { video: VIDEO }), makeNews(2, { video: '/videos/novedades/otra.mp4' })] });

  fireEvent.click(screen.getByLabelText('Novedad siguiente'));
  await finishTransition();

  expect(videoOf('Novedad 2')).toHaveAttribute('src', '/videos/novedades/otra.mp4');
  expect(screen.queryByLabelText('Video del paso a paso: Novedad 1')).not.toBeInTheDocument();
});

test('la novedad con video se muestra lo que dura el video antes de pasar a la siguiente', () => {
  const { container } = renderPanel({ news: [makeNews(1, { video: VIDEO }), makeNews(2)] });
  expect(progressBar(container).style.animationDuration).toBe('7s');

  loadVideo(videoOf('Novedad 1'), 28.4);

  expect(progressBar(container).style.animationDuration).toBe('29s');
});

test('un video más corto que el avance automático no lo acorta', () => {
  const { container } = renderPanel({ news: [makeNews(1, { video: VIDEO }), makeNews(2)] });

  loadVideo(videoOf('Novedad 1'), 3);

  expect(progressBar(container).style.animationDuration).toBe('7s');
});

test('"Ver en grande" abre el video con controles y pausa el carrusel hasta cerrarlo', async () => {
  const { container } = renderPanel({ news: [makeNews(1, { video: VIDEO }), makeNews(2)] });

  fireEvent.click(screen.getByLabelText('Ver video en grande'));

  const dialog = screen.getByRole('dialog', { name: 'Novedad 1' });
  expect(within(dialog).getByLabelText('Video del paso a paso: Novedad 1').controls).toBe(true);
  expect(isPaused(progressBar(container))).toBe(true);

  fireEvent.click(screen.getByLabelText('Cerrar video'));
  await finishTransition();

  expect(isPaused(progressBar(container))).toBe(false);
});

test('con "reducir movimiento" el video no arranca solo y muestra los controles', () => {
  const original = window.matchMedia;
  window.matchMedia = (query) => ({
    matches: query === '(prefers-reduced-motion: reduce)', media: query, addEventListener: jest.fn(), removeEventListener: jest.fn(),
  });
  try {
    renderPanel({ news: [makeNews(1, { video: VIDEO })] });

    const video = videoOf('Novedad 1');
    expect(video.autoplay).toBe(false);
    expect(video.controls).toBe(true);
  } finally {
    window.matchMedia = original;
  }
});

test('el botón de velocidad pasa por x1, x1.25, x1.50, x1.75, x2 y vuelve a x1', () => {
  renderPanel({ news: [makeNews(1, { video: VIDEO })] });
  const video = videoOf('Novedad 1');

  const labels = [];
  for (let i = 0; i < 5; i += 1) {
    const button = screen.getByLabelText(/^Velocidad x/);
    labels.push(button.textContent);
    fireEvent.click(button);
  }

  expect(labels).toEqual(['x1', 'x1.25', 'x1.50', 'x1.75', 'x2']);
  expect(screen.getByLabelText(/^Velocidad x/)).toHaveTextContent('x1');
  expect(video.playbackRate).toBe(1);
});

test('la velocidad cambia la del video y lo que espera el carrusel', () => {
  const { container } = renderPanel({ news: [makeNews(1, { video: VIDEO }), makeNews(2)] });
  const video = videoOf('Novedad 1');
  loadVideo(video, 28);

  fireEvent.click(screen.getByLabelText(/^Velocidad x/)); // x1.25
  fireEvent.click(screen.getByLabelText(/^Velocidad x/)); // x1.50

  expect(video.playbackRate).toBe(1.5);
  expect(progressBar(container).style.animationDuration).toBe('19s');
});

test('en grande se elige la velocidad y vale también para el video chico', () => {
  renderPanel({ news: [makeNews(1, { video: VIDEO })] });

  fireEvent.click(screen.getByLabelText('Ver video en grande'));
  const dialog = screen.getByRole('dialog', { name: 'Novedad 1' });
  const speeds = within(dialog).getByRole('group', { name: 'Velocidad del video' });
  expect(within(speeds).getAllByRole('button').map((button) => button.textContent))
    .toEqual(['x1', 'x1.25', 'x1.50', 'x1.75', 'x2']);

  fireEvent.click(within(speeds).getByText('x2'));

  expect(within(speeds).getByText('x2')).toHaveAttribute('aria-pressed', 'true');
  expect(within(dialog).getByLabelText('Video del paso a paso: Novedad 1').playbackRate).toBe(2);
  expect(videoOf('Novedad 1').playbackRate).toBe(2);
  expect(screen.getByLabelText(/^Velocidad x/)).toHaveTextContent('x2');
});
