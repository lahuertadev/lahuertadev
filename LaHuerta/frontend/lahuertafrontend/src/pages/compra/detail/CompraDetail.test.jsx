import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import CompraDetail from './CompraDetail';
import { ToastProvider } from '../../../context/ToastContext';
import { formatDate } from '../../../utils/date';

jest.mock('axios', () => ({ get: jest.fn(), post: jest.fn() }));

const BUY = {
  id: 12,
  fecha: '2026-10-22',
  importe: '1000.00',
  senia: '0.00',
  outstanding_balance: '300.00',
  payment_status: 'PARCIAL',
  proveedor: { id: 7, nombre: 'Ricardo' },
  items: [],
  payments: [
    { id: 5, fecha_pago: '2026-10-25', tipo_pago: 'Efectivo', importe_abonado: '200.00', importe_aplicado: '200.00' },
    { id: 6, fecha_pago: '2026-10-28', tipo_pago: 'Cheque', importe_abonado: '3000.00', importe_aplicado: '500.00' },
  ],
};

beforeAll(() => {
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
});

const renderDetail = (buy) => {
  axios.get.mockResolvedValue({ data: buy });
  render(
    <ToastProvider>
      <MemoryRouter initialEntries={['/buy/detail/12']}>
        <Routes>
          <Route path="/buy/detail/:id" element={<CompraDetail />} />
          <Route path="/purchase-payment/detail/:id" element={<div>Detalle del pago</div>} />
          <Route path="/buy" element={<div>Listado de compras</div>} />
        </Routes>
      </MemoryRouter>
    </ToastProvider>
  );
};

test('lista los pagos de la compra con lo que cada uno le aplicó', async () => {
  renderDetail(BUY);

  expect(await screen.findByText('Pago N° 00000005')).toBeInTheDocument();
  expect(screen.getByText('Pago N° 00000006')).toBeInTheDocument();
  // El pago 6 cubre varias compras: a esta le aplicó una parte.
  expect(screen.getByText('de un pago de $3.000,00')).toBeInTheDocument();
});

test('un pago lleva a su detalle', async () => {
  renderDetail(BUY);

  fireEvent.click(await screen.findByText('Pago N° 00000005'));

  expect(screen.getByText('Detalle del pago')).toBeInTheDocument();
});

test('sin pagos lo avisa', async () => {
  renderDetail({ ...BUY, payments: [] });

  expect(await screen.findByText('Todavía no tiene pagos.')).toBeInTheDocument();
});

test('un pago anulado se lista como registro con la etiqueta "Pago anulado"', async () => {
  renderDetail({ ...BUY, payments: [{ ...BUY.payments[0], estado_pago: 'ANULADO' }] });

  expect(await screen.findByText('Pago N° 00000005')).toBeInTheDocument();
  expect(screen.getByText('Pago anulado')).toBeInTheDocument();
});

test('un pago con un cheque rechazado lleva la etiqueta "Cheque rechazado", cubra o no toda la compra', async () => {
  renderDetail({
    ...BUY,
    payments: [
      { ...BUY.payments[0], importe_abonado: '0.00', importe_aplicado: '0.00', fallen_check: 'RECHAZADO' },
      { ...BUY.payments[1], fallen_check: 'RECHAZADO' },
    ],
  });

  expect(await screen.findAllByText('Cheque rechazado')).toHaveLength(2);
});

test('un pago con un cheque propio anulado lleva la etiqueta "Cheque anulado"', async () => {
  renderDetail({ ...BUY, payments: [{ ...BUY.payments[1], fallen_check: 'ANULADO' }] });

  expect(await screen.findByText('Cheque anulado')).toBeInTheDocument();
});

test('un pago anulado no muestra la etiqueta del cheque', async () => {
  renderDetail({ ...BUY, payments: [{ ...BUY.payments[1], estado_pago: 'ANULADO', fallen_check: 'RECHAZADO' }] });

  expect(await screen.findByText('Pago anulado')).toBeInTheDocument();
  expect(screen.queryByText('Cheque rechazado')).not.toBeInTheDocument();
});

const CANCELLED = {
  ...BUY,
  estado_compra: 'ANULADA',
  fecha_anulacion: '2026-11-20',
  motivo_anulacion: 'Se cargó dos veces',
};

describe('Compra anulada', () => {
  test('muestra la anulación con su fecha y motivo, y los pagos como registro', async () => {
    renderDetail(CANCELLED);

    expect(await screen.findByText('Anulación')).toBeInTheDocument();
    expect(screen.getByText('Compra anulada')).toBeInTheDocument();
    expect(screen.getByText(formatDate('2026-11-20'))).toBeInTheDocument();
    expect(screen.getByText('Se cargó dos veces')).toBeInTheDocument();
    expect(screen.getByText('Pago N° 00000005')).toBeInTheDocument();
  });

  test('no se puede editar ni anular', async () => {
    renderDetail(CANCELLED);
    await screen.findByText('Anulación');

    expect(screen.queryByRole('button', { name: /Editar/ })).toBeNull();
    expect(screen.queryByRole('button', { name: /Anular/ })).toBeNull();
  });

  test('una compra vigente no muestra la anulación', async () => {
    renderDetail(BUY);
    await screen.findByText('Pago N° 00000005');

    expect(screen.queryByText('Anulación')).toBeNull();
    expect(screen.getByRole('button', { name: /Editar compra/ })).toBeInTheDocument();
  });
});

describe('Anular la compra (en el celular)', () => {
  // Se toma en el beforeEach: al definir el describe todavía no corrió el beforeAll que lo arma.
  let desktopMatchMedia;
  beforeEach(() => {
    desktopMatchMedia = window.matchMedia;
    window.matchMedia = (query) => ({ matches: query.includes('max-width'), media: query, addEventListener: jest.fn(), removeEventListener: jest.fn() });
  });
  afterEach(() => { window.matchMedia = desktopMatchMedia; jest.clearAllMocks(); });

  const openDialog = async (buy = {}) => {
    renderDetail({ ...BUY, senia: '200.00', current_payments: [], ...buy });
    fireEvent.click(await screen.findByRole('button', { name: /Anular/ }));
    return screen.getByRole('dialog');
  };

  test('el diálogo explica qué se anula y cuánto baja la deuda (importe menos seña)', async () => {
    const dialog = await openDialog();

    expect(within(dialog).getByText('00000012')).toBeInTheDocument();
    expect(within(dialog).getByText('Ricardo')).toBeInTheDocument();
    expect(within(dialog).getByText(/La deuda con el proveedor baja \$\s?800/)).toBeInTheDocument();
    expect(within(dialog).getByText(/Vas a anular la compra/)).toHaveTextContent(/\(con \$\s?200,00 de seña\)\. Queda como registro y no se puede editar\./);
    expect(within(dialog).getByRole('button', { name: /Anular compra/ })).toBeInTheDocument();
  });

  test('dice qué pagos vigentes pasan a cuenta y por cuánto', async () => {
    const dialog = await openDialog({ current_payments: [{ id: 5, importe_aplicado: '200.00' }, { id: 6, importe_aplicado: '500.00' }] });

    expect(within(dialog).getByText(/El pago N° 00000005 deja de aplicarle \$\s?200,00/)).toBeInTheDocument();
    expect(within(dialog).getByText(/El pago N° 00000006 deja de aplicarle \$\s?500,00/)).toBeInTheDocument();
  });

  test('sin motivo no se puede confirmar', async () => {
    const dialog = await openDialog();

    expect(within(dialog).getByRole('button', { name: /Anular compra/ })).toBeDisabled();
    fireEvent.change(within(dialog).getByLabelText(/Motivo de la anulación/), { target: { value: '   ' } });
    expect(within(dialog).getByRole('button', { name: /Anular compra/ })).toBeDisabled();
  });

  test('al anular manda el motivo y muestra la compra anulada', async () => {
    axios.post.mockResolvedValue({ data: CANCELLED });
    const dialog = await openDialog();

    fireEvent.change(within(dialog).getByLabelText(/Motivo de la anulación/), { target: { value: ' Se cargó dos veces ' } });
    fireEvent.click(within(dialog).getByRole('button', { name: /Anular compra/ }));

    expect(await screen.findByText('Anulación')).toBeInTheDocument();
    expect(axios.post).toHaveBeenCalledWith(expect.stringMatching(/\/buy\/12\/cancel\/$/), { motivo: 'Se cargó dos veces' });
    expect(screen.getByText('La compra se anuló correctamente.')).toBeInTheDocument();
  });

  test('si el backend la rechaza, muestra el motivo y la compra sigue vigente', async () => {
    axios.post.mockRejectedValue({ response: { data: { detail: 'La compra ya está anulada.' } } });
    const dialog = await openDialog();

    fireEvent.change(within(dialog).getByLabelText(/Motivo de la anulación/), { target: { value: 'Duplicada' } });
    fireEvent.click(within(dialog).getByRole('button', { name: /Anular compra/ }));

    expect(await screen.findByText('La compra ya está anulada.')).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
    expect(screen.queryByText('Anulación')).toBeNull();
  });
});

describe('cuenta corriente del proveedor', () => {
  const MOVEMENTS = [
    { id: 1, fecha: '2026-10-22', tipo: 'COMPRA', descripcion: 'Compra', importe: '1000.00', saldo_anterior: '5000.00', saldo_posterior: '6000.00', numero_cheque: null },
    { id: 2, fecha: '2026-11-02', tipo: 'ANULACION_COMPRA', descripcion: 'Anulación de compra', importe: '-1000.00', saldo_anterior: '6000.00', saldo_posterior: '5000.00', numero_cheque: null },
  ];

  test('muestra los movimientos de la compra con el saldo antes y después', async () => {
    renderDetail({ ...BUY, account_movements: MOVEMENTS });

    expect(await screen.findByRole('heading', { name: 'Cuenta corriente del proveedor' })).toBeInTheDocument();
    expect(screen.getByText('Anulación de compra')).toBeInTheDocument();
    expect(screen.getByText('+$1.000,00')).toBeInTheDocument();
    expect(screen.getByText('-$1.000,00')).toBeInTheDocument();
  });

  test('una compra sin movimientos registrados no muestra la sección', async () => {
    renderDetail({ ...BUY, account_movements: [] });

    await screen.findByText('Pago N° 00000005');
    expect(screen.queryByRole('heading', { name: 'Cuenta corriente del proveedor' })).toBeNull();
  });
});
