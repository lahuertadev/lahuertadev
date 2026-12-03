import pytest
from decimal import Decimal

from compra.service import BuyService
from compra.interfaces import IBuyRepository
from compra.exceptions import BuyNotFoundException, BuySupplierChangeBlockedException, BuyWithPaymentsException
from compra_producto.interfaces import IBuyProductRepository
from core.tests.mocks import mock_purchase, mock_purchase_payment, mock_supplier
from proveedor.interfaces import ISupplierRepository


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


# ── Fake repos ─────────────────────────────────────────────────────────────────

class FakeBuyRepo(IBuyRepository):
    def __init__(self):
        self._items = {}
        self._next_id = 1
        self._saved = []
        self._deleted = []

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

    def delete(self, buy):
        self._items.pop(buy.id, None)
        self._deleted.append(buy)

    def get_applied_payments(self, buy):
        return getattr(self, '_payments', {}).get(buy.id, [])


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


class FakeSupplierRepo(ISupplierRepository):
    def __init__(self):
        self.updated = []

    def get_all_suppliers(self, searchQuery=None, mercado=None): pass
    def get_supplier_by_id(self, id): pass
    def create_supplier(self, data): pass
    def modify_supplier(self, supplier, data): pass
    def delete_supplier(self, supplier): pass

    def update_balance(self, supplier):
        self.updated.append(supplier.cuenta_corriente)

    def get_related_records(self, supplier):
        return []


# ── Helpers ────────────────────────────────────────────────────────────────────

def _make_service():
    return BuyService(
        buy_repository=FakeBuyRepo(),
        buy_product_repository=FakeBuyProductRepo(),
        supplier_repository=FakeSupplierRepo(),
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
        assert len(service.supplier_repository.updated) == 1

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
        calls_before = len(service.supplier_repository.updated)

        service.update_buy(compra.id, {'fecha': '2024-03-01'})

        assert len(service.supplier_repository.updated) == calls_before


# ── Tests: delete_buy ──────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestDeleteBuy:

    def test_delete_not_found_lanza_excepcion(self):
        service = _make_service()

        with pytest.raises(BuyNotFoundException):
            service.delete_buy(999)

    def test_delete_revierte_deuda_neta_del_proveedor(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('800.00'))
        compra = service.buy_repository.create(
            proveedor=supplier, fecha='2024-01-01',
            importe=Decimal('1000.00'), senia=Decimal('200.00'),
        )

        service.delete_buy(compra.id)

        # deuda neta = $1000 - $200 = $800 → CC vuelve a $0
        assert supplier.cuenta_corriente == Decimal('0')

    def test_delete_elimina_la_compra(self):
        service = _make_service()
        compra = service.buy_repository.create(
            proveedor=mock_supplier(), fecha='2024-01-01',
            importe=Decimal('500.00'), senia=Decimal('0'),
        )
        buy_id = compra.id

        service.delete_buy(buy_id)

        assert service.buy_repository.get_by_id(buy_id) is None


    def _buy_with_payments(self, service, *payments):
        buy = service.buy_repository.create(
            proveedor=mock_supplier(cuenta_corriente=Decimal('500.00')), fecha='2024-01-01',
            importe=Decimal('500.00'), senia=Decimal('0'),
        )
        service.buy_repository._payments = {buy.id: list(payments)}
        return buy

    def test_con_un_pago_vigente_no_se_elimina_y_pide_destildarla(self):
        service = _make_service()
        buy = self._buy_with_payments(service, mock_purchase_payment(id=12, estado_pago='VIGENTE'))

        with pytest.raises(BuyWithPaymentsException) as error:
            service.delete_buy(buy.id)

        assert str(error.value) == (
            'No se puede eliminar la compra porque la cubre el pago N° 00000012. '
            'Editá el pago y destildá la compra para poder eliminarla.'
        )
        assert service.buy_repository.get_by_id(buy.id) is buy
        assert buy.proveedor.cuenta_corriente == Decimal('500.00')

    def test_con_un_pago_anulado_no_se_elimina_porque_lo_conserva(self):
        service = _make_service()
        buy = self._buy_with_payments(service, mock_purchase_payment(id=7, estado_pago='ANULADO'))

        with pytest.raises(BuyWithPaymentsException) as error:
            service.delete_buy(buy.id)

        assert str(error.value) == 'No se puede eliminar la compra porque el pago anulado N° 00000007 la conserva como registro.'

    def test_con_pagos_vigentes_y_anulados_los_nombra_a_todos(self):
        service = _make_service()
        buy = self._buy_with_payments(
            service,
            mock_purchase_payment(id=3, estado_pago='ANULADO'),
            mock_purchase_payment(id=5, estado_pago='VIGENTE'),
            mock_purchase_payment(id=9, estado_pago='VIGENTE'),
        )

        with pytest.raises(BuyWithPaymentsException) as error:
            service.delete_buy(buy.id)

        assert str(error.value) == (
            'No se puede eliminar la compra porque la cubren los pagos N° 00000005 y N° 00000009, '
            'y el pago anulado N° 00000003 la conserva como registro.'
        )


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
