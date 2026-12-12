import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios from 'axios';
import CompraBulkForm from './CompraBulkForm';
import { ToastProvider } from '../../../context/ToastContext';
import { buyBulkUrl } from '../../../constants/urls';
import { TUTORIAL_EVENT_NAME, TUTORIAL_EVENTS } from '../../../constants/tutorials';

jest.mock('axios', () => ({ get: jest.fn(), post: jest.fn() }));
jest.mock('../../../components/DatePicker', () => () => <span />);

const SUPPLIERS = [
  { id: 7, label: 'Ricardo', nombre: 'Ricardo', puesto: 27, cuenta_corriente: '5000.00', contactos: [] },
  { id: 8, label: 'Pedro', nombre: 'Pedro', puesto: 20, cuenta_corriente: '0.00', contactos: [] },
];
jest.mock('../shared/useBuyOptions', () => () => ({ suppliers: SUPPLIERS, products: [], saleTypes: [] }));
jest.mock('../shared/useExistingBuySuppliers', () => () => []);

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
});
afterEach(() => jest.clearAllMocks());

const renderForm = () =>
  render(
    <ToastProvider>
      <MemoryRouter>
        <CompraBulkForm />
      </MemoryRouter>
    </ToastProvider>
  );

const chooseSupplier = (card, name) => {
  const input = card.querySelector('input[role="combobox"]');
  fireEvent.mouseDown(input);
  fireEvent.change(input, { target: { value: name } });
  fireEvent.click(screen.getByText(name, { selector: 'span' }));
};

const typeAmount = (card, field, value) =>
  fireEvent.change(card.querySelector(`input[name^="${field}_"]`), { target: { value } });

test('el total de la carga suma las compras y se cuentan las filas', async () => {
  renderForm();

  expect(screen.getByText('Total de la carga · 1 compra')).toBeInTheDocument();

  fireEvent.click(screen.getByRole('button', { name: /Agregar proveedor/ }));
  const [first, second] = screen.getAllByTestId('bulk-buy-card');
  typeAmount(first, 'importe', '1000');
  typeAmount(first, 'senia', '200');
  typeAmount(second, 'importe', '500');

  expect(screen.getByText('Total de la carga · 2 compras')).toBeInTheDocument();
  await waitFor(() => expect(screen.getByTestId('bulk-load-total').textContent).toContain('$1.300,00'));
});

test('confirma las compras solo con el importe total, sin productos', async () => {
  axios.post.mockResolvedValue({ data: { creadas: [{ index: 0, compra: { id: 1, importe: '800.00', proveedor: { nombre: 'Ricardo' } } }], errores: [] } });
  renderForm();

  const [card] = screen.getAllByTestId('bulk-buy-card');
  chooseSupplier(card, 'Ricardo');
  typeAmount(card, 'importe', '1000');
  typeAmount(card, 'senia', '200');

  fireEvent.click(screen.getByRole('button', { name: 'Confirmar 1 compra' }));

  await waitFor(() => expect(axios.post).toHaveBeenCalled());
  const [url, payload] = axios.post.mock.calls[0];
  expect(url).toBe(buyBulkUrl);
  expect(payload.compras).toEqual([{ proveedor: 7, senia: 200, importe: 1000 }]);
});

test('al guardar todas avisa al tutorial (mismo evento que la carga simple)', async () => {
  axios.post.mockResolvedValue({ data: { creadas: [{ index: 0, compra: { id: 31, importe: '1000.00', proveedor: { nombre: 'Ricardo' } } }], errores: [] } });
  const listener = jest.fn();
  window.addEventListener(TUTORIAL_EVENT_NAME, listener);
  renderForm();

  const [card] = screen.getAllByTestId('bulk-buy-card');
  chooseSupplier(card, 'Ricardo');
  typeAmount(card, 'importe', '1000');
  fireEvent.click(screen.getByRole('button', { name: 'Confirmar 1 compra' }));

  await waitFor(() => expect(listener).toHaveBeenCalled());
  expect(listener.mock.calls[0][0].detail).toEqual({ name: TUTORIAL_EVENTS.purchaseCreated, id: 31 });
  window.removeEventListener(TUTORIAL_EVENT_NAME, listener);
});

test('sin importe no se puede confirmar', () => {
  renderForm();

  const [card] = screen.getAllByTestId('bulk-buy-card');
  chooseSupplier(card, 'Ricardo');

  expect(screen.getByRole('button', { name: 'Confirmar 1 compra' })).toBeDisabled();
});
