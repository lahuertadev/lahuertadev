import React from 'react';
import { render, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { PRINT_MESSAGES, useAutoPrint } from './useAutoPrint';

const View = ({ ready, failed }) => {
  useAutoPrint({ ready, failed });
  return null;
};

const renderView = (url, props) => render(<MemoryRouter initialEntries={[url]}><View {...props} /></MemoryRouter>);

beforeEach(() => {
  window.print = jest.fn();
});

test('con ?print=1 abre el diálogo de impresión cuando el comprobante cargó', async () => {
  renderView('/bill/detail/5?print=1', { ready: true, failed: false });

  await waitFor(() => expect(window.print).toHaveBeenCalledTimes(1));
});

test('no imprime mientras el comprobante está cargando', async () => {
  renderView('/bill/detail/5?print=1', { ready: false, failed: false });

  await new Promise((resolve) => setTimeout(resolve, 50));
  expect(window.print).not.toHaveBeenCalled();
});

test('sin ?print=1 la vista no imprime sola', async () => {
  renderView('/bill/detail/5', { ready: true, failed: false });

  await new Promise((resolve) => setTimeout(resolve, 50));
  expect(window.print).not.toHaveBeenCalled();
});

describe('dentro de un iframe', () => {
  const parentWindow = { postMessage: jest.fn() };
  let parentSpy;

  beforeEach(() => {
    parentSpy = jest.spyOn(window, 'parent', 'get').mockReturnValue(parentWindow);
  });

  afterEach(() => {
    parentSpy.mockRestore();
    parentWindow.postMessage.mockClear();
  });

  test('avisa a la pantalla que lo abrió cuándo empieza y cuándo termina la impresión', async () => {
    renderView('/bill/detail/5?print=1', { ready: true, failed: false });
    await waitFor(() => expect(window.print).toHaveBeenCalled());

    window.dispatchEvent(new Event('afterprint'));

    expect(parentWindow.postMessage).toHaveBeenCalledWith({ type: PRINT_MESSAGES.started }, window.location.origin);
    expect(parentWindow.postMessage).toHaveBeenCalledWith({ type: PRINT_MESSAGES.done }, window.location.origin);
  });

  test('si el comprobante no cargó avisa el error y no imprime', () => {
    renderView('/bill/detail/5?print=1', { ready: false, failed: true });

    expect(parentWindow.postMessage).toHaveBeenCalledWith({ type: PRINT_MESSAGES.failed }, window.location.origin);
    expect(window.print).not.toHaveBeenCalled();
  });
});
