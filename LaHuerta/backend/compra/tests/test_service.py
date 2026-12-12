import datetime
import pytest
from decimal import Decimal
from django.utils import timezone

from compra.service import BuyService
from compra.interfaces import IBuyRepository
from compra.exceptions import (
    BuyCancelBlockedException,
    BuyEditBlockedException,
    BuyNotFoundException,
    BuySupplierChangeBlockedException,
)
from compra_producto.interfaces import IBuyProductRepository
from core.tests.mocks import mock_purchase, mock_supplier
from proveedor.constants import AccountMovementType
from proveedor.tests.fakes import make_account_service


# ── Helpers ────────────────────────────────────────────────────────────────────

# ── Tests: calculate_payment_status ───────────────────────────────────────────

class TestCalculatePaymentStatus:

    def test_sin_pagos_ni_senia_retorna_pendiente(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('0'), total_payments=Decimal('0'))
        assert BuyService.calculate_payment_status(buy) == 'PENDIENTE'

    def test_pago_parcial_retorna_parcial(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('0'), total_payments=Decimal('500.00'))
        assert BuyService.calculate_payment_status(buy) == 'PARCIAL'

    def test_pago_completo_retorna_abonado(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('0'), total_payments=Decimal('1000.00'))
        assert BuyService.calculate_payment_status(buy) == 'ABONADO'

    def test_senia_cubre_todo_retorna_abonado(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('1000.00'), total_payments=Decimal('0'))
        assert BuyService.calculate_payment_status(buy) == 'ABONADO'

    def test_senia_parcial_retorna_parcial(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('300.00'), total_payments=Decimal('0'))
        assert BuyService.calculate_payment_status(buy) == 'PARCIAL'

    def test_senia_mas_pagos_cubren_todo_retorna_abonado(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('400.00'), total_payments=Decimal('600.00'))
        assert BuyService.calculate_payment_status(buy) == 'ABONADO'


# ── Tests: calculate_outstanding_balance ──────────────────────────────────────

class TestCalculateOutstandingBalance:

    def test_sin_pagos_retorna_importe_completo(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('0'), total_payments=Decimal('0'))
        assert BuyService.calculate_outstanding_balance(buy) == Decimal('1000.00')

    def test_pago_parcial_retorna_diferencia(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('0'), total_payments=Decimal('300.00'))
        assert BuyService.calculate_outstanding_balance(buy) == Decimal('700.00')

    def test_pago_completo_retorna_cero(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('0'), total_payments=Decimal('1000.00'))
        assert BuyService.calculate_outstanding_balance(buy) == Decimal('0')

    def test_overpaid_nunca_retorna_negativo(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('0'), total_payments=Decimal('1200.00'))
        assert BuyService.calculate_outstanding_balance(buy) == Decimal('0')

    def test_senia_reduce_saldo(self):
        buy = mock_purchase(importe=Decimal('1000.00'), senia=Decimal('250.00'), total_payments=Decimal('0'))
        assert BuyService.calculate_outstanding_balance(buy) == Decimal('750.00')

    def test_compra_anulada_no_tiene_saldo(self):
        buy = mock_purchase(
            importe=Decimal('1000.00'), senia=Decimal('0'), total_payments=Decimal('300.00'), estado_compra='ANULADA',
        )
        assert BuyService.calculate_outstanding_balance(buy) == Decimal('0')


# ── Fake repos ─────────────────────────────────────────────────────────────────

class FakeBuyRepo(IBuyRepository):
    def __init__(self):
        self._items = {}
        self._next_id = 1
        self._saved = []
        self._updated = []

    def get_all(self, proveedor_id=None, fecha_desde=None, fecha_hasta=None, importe_min=None, importe_max=None, supplier=None, payment_status=None):
        return list(self._items.values())

    def get_by_id(self, id):
        return self._items.get(int(id))

    def create(self, proveedor, fecha, importe, senia):
        buy = mock_purchase(id=self._next_id, proveedor=proveedor, fecha=fecha, importe=importe, senia=senia)
        self._next_id += 1
        # Pagos vigentes de la compra (pagocompra_set.filter(estado_pago=VIGENTE)).
        buy.pagocompra_set.filter.return_value.exists.return_value = False
        self._items[buy.id] = buy
        return buy

    def save(self, buy):
        self._saved.append(buy)
        return buy

    def update(self, buy, data):
        for field, value in data.items():
            setattr(buy, field, value)
        self._updated.append((buy, data))
        return buy


class FakeBuyProductRepo(IBuyProductRepository):
    def __init__(self):
        self.created = []
        self.replaced = []

    def verify_product_on_buys(self, product_id):
        return False

    def create_products(self, buy, products):
        self.created.append((buy, products))

    def replace_products(self, buy, products):
        self.replaced.append((buy, products))


# ── Helpers ────────────────────────────────────────────────────────────────────

def _make_service():
    return BuyService(
        buy_repository=FakeBuyRepo(),
        buy_product_repository=FakeBuyProductRepo(),
        account_service=make_account_service()[0],
    )


def _make_products(*prices):
    return [{'cantidad_producto': Decimal('1'), 'precio_bulto': Decimal(str(p))} for p in prices]


# ── Tests: create_buy ──────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestCreateBuy:

    def test_importe_es_subtotal_bruto_sin_descontar_senia(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('0'))

        compra = service.create_buy({
            'proveedor': supplier,
            'fecha': '2024-01-01',
            'senia': Decimal('200.00'),
            'items': _make_products(600, 400),  # subtotal = $1000
        })

        assert compra.importe == Decimal('1000.00')

    def test_create_incrementa_cc_por_deuda_neta(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('0'))

        service.create_buy({
            'proveedor': supplier,
            'fecha': '2024-01-01',
            'senia': Decimal('200.00'),
            'items': _make_products(600, 400),  # importe = $1000, deuda neta = $800
        })

        assert supplier.cuenta_corriente == Decimal('800.00')
        assert len(service.account_service.account_repository.updated) == 1

    def test_create_sin_senia_cc_refleja_importe_completo(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('500.00'))

        service.create_buy({
            'proveedor': supplier,
            'fecha': '2024-01-01',
            'items': _make_products(1000),
        })

        assert supplier.cuenta_corriente == Decimal('1500.00')

    def test_create_llama_create_products(self):
        service = _make_service()
        products = _make_products(500, 300)

        service.create_buy({
            'proveedor': mock_supplier(),
            'fecha': '2024-01-01',
            'items': products,
        })

        assert len(service.buy_product_repository.created) == 1


    def test_create_solo_con_el_importe_usa_ese_importe_y_no_crea_productos(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('3500000.00'))

        compra = service.create_buy({
            'proveedor': supplier,
            'fecha': '2026-12-10',
            'importe': Decimal('2000000.00'),
            'senia': Decimal('200000.00'),
            'items': [],
        })

        assert compra.importe == Decimal('2000000.00')
        assert compra.senia == Decimal('200000.00')
        assert service.buy_product_repository.created == []
        assert supplier.cuenta_corriente == Decimal('5300000.00')

    def test_create_solo_con_el_importe_sin_items_en_los_datos(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('0'))

        compra = service.create_buy({'proveedor': supplier, 'fecha': '2026-12-10', 'importe': Decimal('500.00')})

        assert compra.importe == Decimal('500.00')
        assert supplier.cuenta_corriente == Decimal('500.00')


# ── Tests: update_buy ──────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestUpdateBuy:

    def test_update_not_found_lanza_excepcion(self):
        service = _make_service()

        with pytest.raises(BuyNotFoundException):
            service.update_buy(999, {'fecha': '2024-02-01'})

    def test_update_nuevo_importe_ajusta_cc(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))
        compra = service.buy_repository.create(
            proveedor=supplier, fecha='2024-01-01',
            importe=Decimal('1000.00'), senia=Decimal('0'),
        )

        service.update_buy(compra.id, {
            'items': _make_products(700),  # nuevo importe = $700
        })

        # diferencia = $700 - $1000 = -$300 → CC baja $300
        assert supplier.cuenta_corriente == Decimal('700.00')

    def test_update_nueva_senia_ajusta_cc(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))
        compra = service.buy_repository.create(
            proveedor=supplier, fecha='2024-01-01',
            importe=Decimal('1000.00'), senia=Decimal('0'),
        )

        service.update_buy(compra.id, {
            'senia': Decimal('200.00'),  # seña sube → deuda neta baja $200
        })

        assert supplier.cuenta_corriente == Decimal('800.00')

    def test_update_cambio_de_proveedor_transfiere_deuda(self):
        service = _make_service()
        old_supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))
        new_supplier = mock_supplier(cuenta_corriente=Decimal('0'))
        compra = service.buy_repository.create(
            proveedor=old_supplier, fecha='2024-01-01',
            importe=Decimal('1000.00'), senia=Decimal('0'),
        )

        service.update_buy(compra.id, {'proveedor': new_supplier})

        assert old_supplier.cuenta_corriente == Decimal('0')
        assert new_supplier.cuenta_corriente == Decimal('1000.00')

    def test_update_cambio_de_proveedor_con_pagos_lanza_excepcion(self):
        service = _make_service()
        old_supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))
        new_supplier = mock_supplier(cuenta_corriente=Decimal('0'))
        compra = service.buy_repository.create(
            proveedor=old_supplier, fecha='2024-01-01',
            importe=Decimal('1000.00'), senia=Decimal('0'),
        )
        compra.pagocompra_set.filter.return_value.exists.return_value = True

        with pytest.raises(BuySupplierChangeBlockedException):
            service.update_buy(compra.id, {'proveedor': new_supplier})

        assert old_supplier.cuenta_corriente == Decimal('1000.00')
        assert new_supplier.cuenta_corriente == Decimal('0')
        assert compra.proveedor is old_supplier

    def test_update_con_pagos_sin_cambiar_proveedor_no_bloquea(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))
        compra = service.buy_repository.create(
            proveedor=supplier, fecha='2024-01-01',
            importe=Decimal('1000.00'), senia=Decimal('0'),
        )
        compra.pagocompra_set.filter.return_value.exists.return_value = True

        service.update_buy(compra.id, {'proveedor': supplier, 'fecha': '2024-03-01'})

        assert compra.fecha == '2024-03-01'


    def test_update_sin_cambios_no_modifica_cc(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))
        compra = service.buy_repository.create(
            proveedor=supplier, fecha='2024-01-01',
            importe=Decimal('1000.00'), senia=Decimal('0'),
        )
        calls_before = len(service.account_service.account_repository.updated)

        service.update_buy(compra.id, {'fecha': '2024-03-01'})

        assert len(service.account_service.account_repository.updated) == calls_before


    def test_update_con_importe_pasa_a_solo_total_y_quita_el_detalle(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))
        compra = service.buy_repository.create(
            proveedor=supplier, fecha='2024-01-01',
            importe=Decimal('1000.00'), senia=Decimal('0'),
        )

        service.update_buy(compra.id, {'importe': Decimal('1500.00')})

        assert compra.importe == Decimal('1500.00')
        assert service.buy_product_repository.replaced == [(compra, [])]
        assert supplier.cuenta_corriente == Decimal('1500.00')

    def test_update_con_items_recalcula_el_importe_y_reemplaza_el_detalle(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))
        compra = service.buy_repository.create(
            proveedor=supplier, fecha='2024-01-01',
            importe=Decimal('1000.00'), senia=Decimal('0'),
        )
        products = _make_products(300, 200)

        service.update_buy(compra.id, {'items': products})

        assert compra.importe == Decimal('500.00')
        assert service.buy_product_repository.replaced == [(compra, products)]

    def test_update_sin_importe_ni_items_no_toca_el_detalle(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))
        compra = service.buy_repository.create(
            proveedor=supplier, fecha='2024-01-01',
            importe=Decimal('1000.00'), senia=Decimal('0'),
        )

        service.update_buy(compra.id, {'senia': Decimal('100.00')})

        assert compra.importe == Decimal('1000.00')
        assert service.buy_product_repository.replaced == []


# ── Tests: cancel_buy ──────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestCancelBuy:

    def _create_buy(self, service, balance='800.00', amount='1000.00', sign='200.00'):
        return service.buy_repository.create(
            proveedor=mock_supplier(cuenta_corriente=Decimal(balance)), fecha='2024-01-01',
            importe=Decimal(amount), senia=Decimal(sign),
        )

    def test_not_found_lanza_excepcion(self):
        service = _make_service()

        with pytest.raises(BuyNotFoundException):
            service.cancel_buy(999, 'Se cargó dos veces')

    def test_descuenta_la_deuda_neta_de_la_cuenta_corriente(self):
        service = _make_service()
        buy = self._create_buy(service)

        service.cancel_buy(buy.id, 'Se cargó dos veces')

        # deuda neta = $1000 - $200 de seña = $800 → la CC vuelve a $0
        assert buy.proveedor.cuenta_corriente == Decimal('0')
        assert service.account_service.account_repository.updated == [Decimal('0')]

    def test_con_pagos_la_cuenta_corriente_queda_a_favor(self):
        # Compra de $500.000 con un pago vigente de $300.000: la CC era $200.000 y queda en -$300.000,
        # lo que el proveedor tiene a favor de La Huerta (el pago no se toca).
        service = _make_service()
        buy = self._create_buy(service, balance='200000.00', amount='500000.00', sign='0')

        service.cancel_buy(buy.id, 'La operación se cayó')

        assert buy.proveedor.cuenta_corriente == Decimal('-300000.00')

    def test_marca_la_compra_anulada_con_fecha_y_motivo(self):
        service = _make_service()
        buy = self._create_buy(service)

        result = service.cancel_buy(buy.id, 'Se cargó dos veces')

        assert result is buy
        assert buy.estado_compra == 'ANULADA'
        assert buy.fecha_anulacion is not None
        assert buy.motivo_anulacion == 'Se cargó dos veces'

    def test_no_elimina_la_compra(self):
        service = _make_service()
        buy = self._create_buy(service)

        service.cancel_buy(buy.id, 'Se cargó dos veces')

        assert service.buy_repository.get_by_id(buy.id) is buy

    def test_anular_dos_veces_lanza_excepcion_y_no_toca_la_cuenta_corriente(self):
        service = _make_service()
        buy = self._create_buy(service)
        service.cancel_buy(buy.id, 'Se cargó dos veces')

        with pytest.raises(BuyCancelBlockedException) as error:
            service.cancel_buy(buy.id, 'Otra vez')

        assert str(error.value) == 'La compra ya está anulada.'
        assert buy.proveedor.cuenta_corriente == Decimal('0')
        assert buy.motivo_anulacion == 'Se cargó dos veces'

    def test_no_se_puede_editar_una_compra_anulada(self):
        service = _make_service()
        buy = self._create_buy(service)
        service.cancel_buy(buy.id, 'Se cargó dos veces')

        with pytest.raises(BuyEditBlockedException) as error:
            service.update_buy(buy.id, {'fecha': '2024-03-01'})

        assert str(error.value) == 'No se puede editar una compra anulada.'
        assert buy.fecha == '2024-01-01'


# ── Tests: create_bulk_buys ────────────────────────────────────────────────────

@pytest.mark.django_db
class TestCreateBulkBuys:

    def _data(self, supplier, *prices):
        return {'proveedor': supplier, 'fecha': '2024-01-01', 'items': _make_products(*prices)}

    def test_crea_una_compra_por_proveedor(self):
        service = _make_service()
        supplier_a = mock_supplier()
        supplier_b = mock_supplier()

        created, failed = service.create_bulk_buys([
            (0, self._data(supplier_a, 1000)),
            (1, self._data(supplier_b, 500)),
        ])

        assert [index for index, _ in created] == [0, 1]
        assert failed == []
        assert created[0][1].proveedor is supplier_a
        assert created[1][1].proveedor is supplier_b

    def test_cada_compra_ajusta_la_cc_de_su_proveedor(self):
        service = _make_service()
        supplier_a = mock_supplier(cuenta_corriente=Decimal('100.00'))
        supplier_b = mock_supplier(cuenta_corriente=Decimal('0'))

        service.create_bulk_buys([
            (0, self._data(supplier_a, 1000)),
            (1, self._data(supplier_b, 500)),
        ])

        assert supplier_a.cuenta_corriente == Decimal('1100.00')
        assert supplier_b.cuenta_corriente == Decimal('500.00')

    def test_una_compra_que_falla_no_impide_guardar_las_demas(self):
        service = _make_service()
        original_create = service.buy_repository.create

        def create_failing_for_b(proveedor, **kwargs):
            if proveedor is supplier_b:
                raise Exception('Error al guardar la compra.')
            return original_create(proveedor=proveedor, **kwargs)

        service.buy_repository.create = create_failing_for_b
        supplier_a = mock_supplier()
        supplier_b = mock_supplier()
        supplier_c = mock_supplier()

        created, failed = service.create_bulk_buys([
            (0, self._data(supplier_a, 1000)),
            (1, self._data(supplier_b, 500)),
            (2, self._data(supplier_c, 300)),
        ])

        assert [index for index, _ in created] == [0, 2]
        assert [index for index, _ in failed] == [1]
        assert str(failed[0][1]) == 'Error al guardar la compra.'
        assert supplier_b.cuenta_corriente == Decimal('0')

    def test_conserva_los_indices_recibidos(self):
        service = _make_service()

        created, _ = service.create_bulk_buys([
            (3, self._data(mock_supplier(), 1000)),
            (7, self._data(mock_supplier(), 500)),
        ])

        assert [index for index, _ in created] == [3, 7]

    def test_lista_vacia_no_crea_nada(self):
        service = _make_service()

        created, failed = service.create_bulk_buys([])

        assert created == []
        assert failed == []


# ── Tests: movimientos de cuenta corriente ────────────────────────────────────

def _movements(service):
    return service.account_service.account_repository.movements


def _summary(movement):
    return (movement.tipo, movement.saldo_anterior, movement.importe, movement.saldo_posterior)


class TestAccountMovements:

    def _create(self, service, supplier, sign='0'):
        return service.create_buy({
            'proveedor': supplier,
            'fecha': datetime.date(2026, 12, 2),
            'senia': Decimal(sign),
            'items': _make_products(450000),
        })

    def test_create_registra_la_compra_con_su_deuda_neta(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('2730000.00'))

        buy = self._create(service, supplier, sign='50000')

        [movement] = _movements(service)
        assert _summary(movement) == (
            AccountMovementType.PURCHASE, Decimal('2730000.00'), Decimal('400000'), Decimal('3130000.00'),
        )
        assert movement.fecha == datetime.date(2026, 12, 2)
        assert movement.origin == {'compra': buy}

    def test_create_pagada_entera_con_senia_no_registra_movimiento(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('100.00'))

        self._create(service, supplier, sign='450000')

        assert _movements(service) == []
        assert supplier.cuenta_corriente == Decimal('100.00')

    def test_update_registra_la_diferencia_como_edicion(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('0'))
        buy = self._create(service, supplier)

        service.update_buy(buy.id, {'items': _make_products(500000)})

        edit = _movements(service)[-1]
        assert _summary(edit) == (
            AccountMovementType.PURCHASE_EDIT, Decimal('450000'), Decimal('50000'), Decimal('500000'),
        )
        assert edit.fecha == timezone.localdate()
        assert edit.origin == {'compra': buy}

    def test_update_sin_cambio_de_deuda_no_registra_movimiento(self):
        service = _make_service()
        buy = self._create(service, mock_supplier(cuenta_corriente=Decimal('0')))

        service.update_buy(buy.id, {'fecha': datetime.date(2026, 12, 3)})

        assert len(_movements(service)) == 1

    def test_update_con_cambio_de_proveedor_registra_un_movimiento_en_cada_uno(self):
        service = _make_service()
        old_supplier = mock_supplier(cuenta_corriente=Decimal('0'))
        new_supplier = mock_supplier(cuenta_corriente=Decimal('100.00'))
        buy = self._create(service, old_supplier)

        service.update_buy(buy.id, {'proveedor': new_supplier})

        _, taken_out, added = _movements(service)
        assert taken_out.proveedor is old_supplier
        assert _summary(taken_out) == (
            AccountMovementType.PURCHASE_EDIT, Decimal('450000'), Decimal('-450000'), Decimal('0'),
        )
        assert added.proveedor is new_supplier
        assert _summary(added) == (
            AccountMovementType.PURCHASE_EDIT, Decimal('100.00'), Decimal('450000'), Decimal('450100.00'),
        )

    def test_cancel_registra_la_anulacion(self):
        service = _make_service()
        buy = self._create(service, mock_supplier(cuenta_corriente=Decimal('0')), sign='50000')

        service.cancel_buy(buy.id, 'Se cargó dos veces')

        cancellation = _movements(service)[-1]
        assert _summary(cancellation) == (
            AccountMovementType.PURCHASE_CANCEL, Decimal('400000'), Decimal('-400000'), Decimal('0'),
        )
        assert cancellation.fecha == timezone.localdate()
        assert cancellation.origin == {'compra': buy}
