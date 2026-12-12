import pytest
from decimal import Decimal
from django.utils import timezone

from core.tests.mocks import mock_container_type, mock_empty_movement, mock_supplier
from movimiento_vacio.service import EmptyMovementService
from movimiento_vacio.interfaces import IEmptyMovementRepository
from movimiento_vacio.exceptions import EmptyMovementNotFoundException
from movimiento_vacio.constants import EmptyMovementType
from proveedor.constants import AccountMovementType
from proveedor.tests.fakes import make_account_service


# ── Fake repos ─────────────────────────────────────────────────────────────────

class FakeEmptyMovementRepo(IEmptyMovementRepository):
    def __init__(self):
        self._items = {}
        self._next_id = 1
        self.saved = []
        self.deleted = []
        self.created_containers = []
        self.replaced_containers = []

    def get_all(self, supplier_name=None, movement_type=None, date_from=None, date_to=None, amount=None):
        return list(self._items.values())

    def get_by_id(self, id):
        return self._items.get(int(id))

    def create(self, supplier, date, movement_type, receipt_number, amount):
        movement = mock_empty_movement(
            id=self._next_id, proveedor=supplier, fecha=date, tipo=movement_type,
            nro_comprobante=receipt_number, importe=amount,
        )
        self._next_id += 1
        self._items[movement.id] = movement
        return movement

    def save(self, movement):
        self.saved.append(movement)
        return movement

    def delete(self, movement):
        self._items.pop(movement.id, None)
        self.deleted.append(movement)

    def create_containers(self, movement, containers):
        self.created_containers.append((movement, containers))

    def replace_containers(self, movement, containers):
        self.replaced_containers.append((movement, containers))

    def verify_movements_with_container_type_id(self, container_type_id):
        return False


# ── Helpers ────────────────────────────────────────────────────────────────────

def _make_service():
    return EmptyMovementService(
        empty_movement_repository=FakeEmptyMovementRepo(),
        account_service=make_account_service()[0],
    )


def _make_containers(*lines):
    '''Cada línea es (cantidad, precio_unitario).'''
    return [
        {'tipo_contenedor': mock_container_type(id=index), 'cantidad': quantity, 'precio_unitario': Decimal(str(price))}
        for index, (quantity, price) in enumerate(lines, start=1)
    ]


def _create(service, supplier, movement_type, *lines):
    return service.create_movement({
        'proveedor': supplier,
        'fecha': '2026-07-14',
        'tipo': movement_type,
        'nro_comprobante': '264768',
        'contenedores': _make_containers(*lines),
    })


# ── Tests: create_movement ─────────────────────────────────────────────────────

class TestCreateMovement:

    def test_importe_es_suma_de_cantidad_por_precio(self):
        service = _make_service()

        movement = _create(service, mock_supplier(), EmptyMovementType.RETURN, (18, 4000), (10, 2000))

        assert movement.importe == Decimal('92000')

    def test_carga_suma_importe_a_la_cc(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))

        _create(service, supplier, EmptyMovementType.LOAD, (100, 4000))

        assert supplier.cuenta_corriente == Decimal('401000.00')
        assert len(service.account_service.account_repository.updated) == 1

    def test_devolucion_resta_importe_de_la_cc(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('400000.00'))

        _create(service, supplier, EmptyMovementType.RETURN, (18, 4000))

        assert supplier.cuenta_corriente == Decimal('328000.00')

    def test_devolucion_parcial_solo_descuenta_lo_devuelto(self):
        service = _make_service()
        supplier = mock_supplier()

        _create(service, supplier, EmptyMovementType.LOAD, (100, 4000))
        _create(service, supplier, EmptyMovementType.RETURN, (70, 4000))

        # Los 30 vacíos no devueltos quedan como deuda en la CC.
        assert supplier.cuenta_corriente == Decimal('120000')

    def test_create_persiste_renglones(self):
        service = _make_service()

        movement = _create(service, mock_supplier(), EmptyMovementType.LOAD, (5, 1000), (3, 2000))

        assert len(service.empty_movement_repository.created_containers) == 1
        created_movement, containers = service.empty_movement_repository.created_containers[0]
        assert created_movement is movement
        assert len(containers) == 2


# ── Tests: update_movement ─────────────────────────────────────────────────────

class TestUpdateMovement:

    def test_update_inexistente_lanza_excepcion(self):
        service = _make_service()

        with pytest.raises(EmptyMovementNotFoundException):
            service.update_movement(999, {'fecha': '2026-07-15'})

    def test_update_renglones_recalcula_importe_y_ajusta_cc_por_diferencia(self):
        service = _make_service()
        supplier = mock_supplier()
        movement = _create(service, supplier, EmptyMovementType.LOAD, (10, 1000))  # CC = 10000

        service.update_movement(movement.id, {'contenedores': _make_containers((15, 1000))})

        assert movement.importe == Decimal('15000')
        assert supplier.cuenta_corriente == Decimal('15000')
        assert len(service.empty_movement_repository.replaced_containers) == 1

    def test_update_de_carga_a_devolucion_invierte_el_efecto(self):
        service = _make_service()
        supplier = mock_supplier()
        movement = _create(service, supplier, EmptyMovementType.LOAD, (10, 1000))  # CC = 10000

        service.update_movement(movement.id, {'tipo': EmptyMovementType.RETURN})

        assert supplier.cuenta_corriente == Decimal('-10000')

    def test_update_cambio_de_proveedor_mueve_el_efecto(self):
        service = _make_service()
        old_supplier = mock_supplier()
        new_supplier = mock_supplier(cuenta_corriente=Decimal('500'))
        movement = _create(service, old_supplier, EmptyMovementType.RETURN, (10, 1000))  # old CC = -10000

        service.update_movement(movement.id, {'proveedor': new_supplier})

        assert old_supplier.cuenta_corriente == Decimal('0')
        assert new_supplier.cuenta_corriente == Decimal('-9500')
        assert movement.proveedor is new_supplier

    def test_update_sin_cambios_de_importe_no_toca_cc(self):
        service = _make_service()
        supplier = mock_supplier()
        movement = _create(service, supplier, EmptyMovementType.LOAD, (10, 1000))
        updates_before = len(service.account_service.account_repository.updated)

        service.update_movement(movement.id, {'fecha': '2026-07-20', 'nro_comprobante': None})

        assert supplier.cuenta_corriente == Decimal('10000')
        assert len(service.account_service.account_repository.updated) == updates_before
        assert movement.fecha == '2026-07-20'
        assert movement.nro_comprobante is None
        assert len(service.empty_movement_repository.replaced_containers) == 0


# ── Tests: delete_movement ─────────────────────────────────────────────────────

class TestDeleteMovement:

    def test_delete_inexistente_lanza_excepcion(self):
        service = _make_service()

        with pytest.raises(EmptyMovementNotFoundException):
            service.delete_movement(999)

    def test_delete_carga_revierte_cc(self):
        service = _make_service()
        supplier = mock_supplier()
        movement = _create(service, supplier, EmptyMovementType.LOAD, (10, 1000))

        service.delete_movement(movement.id)

        assert supplier.cuenta_corriente == Decimal('0')
        assert service.empty_movement_repository.deleted == [movement]

    def test_delete_devolucion_revierte_cc(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('50000'))
        movement = _create(service, supplier, EmptyMovementType.RETURN, (10, 1000))  # CC = 40000

        service.delete_movement(movement.id)

        assert supplier.cuenta_corriente == Decimal('50000')


# ── Tests: movimientos de cuenta corriente ────────────────────────────────────

def _movements(service):
    return service.account_service.account_repository.movements


def _summary(movement):
    return (movement.tipo, movement.saldo_anterior, movement.importe, movement.saldo_posterior)


class TestEmptyMovementAccountMovements:

    def test_carga_registra_carga_de_vacios(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))

        movement = _create(service, supplier, EmptyMovementType.LOAD, (10, 4000))

        [account_movement] = _movements(service)
        assert _summary(account_movement) == (
            AccountMovementType.EMPTIES_LOAD, Decimal('1000.00'), Decimal('40000'), Decimal('41000.00'),
        )
        assert account_movement.fecha == '2026-07-14'
        assert account_movement.origin == {'movimiento_vacio': movement}

    def test_devolucion_registra_devolucion_de_vacios(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('100000.00'))

        _create(service, supplier, EmptyMovementType.RETURN, (20, 4000))

        [account_movement] = _movements(service)
        assert _summary(account_movement) == (
            AccountMovementType.EMPTIES_RETURN, Decimal('100000.00'), Decimal('-80000'), Decimal('20000.00'),
        )

    def test_update_registra_la_diferencia_como_edicion(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('0'))
        movement = _create(service, supplier, EmptyMovementType.LOAD, (10, 4000))

        service.update_movement(movement.id, {'contenedores': _make_containers((12, 4000))})

        edit = _movements(service)[-1]
        assert _summary(edit) == (
            AccountMovementType.EMPTIES_EDIT, Decimal('40000'), Decimal('8000'), Decimal('48000'),
        )
        assert edit.fecha == timezone.localdate()
        assert edit.origin == {'movimiento_vacio': movement}

    def test_update_con_cambio_de_proveedor_registra_un_movimiento_en_cada_uno(self):
        service = _make_service()
        old_supplier = mock_supplier(cuenta_corriente=Decimal('0'))
        new_supplier = mock_supplier(cuenta_corriente=Decimal('0'))
        movement = _create(service, old_supplier, EmptyMovementType.LOAD, (10, 4000))

        service.update_movement(movement.id, {'proveedor': new_supplier})

        _, taken_out, added = _movements(service)
        assert (taken_out.proveedor, taken_out.importe) == (old_supplier, Decimal('-40000'))
        assert (added.proveedor, added.importe) == (new_supplier, Decimal('40000'))
        assert {taken_out.tipo, added.tipo} == {AccountMovementType.EMPTIES_EDIT}

    def test_delete_registra_la_eliminacion(self):
        service = _make_service()
        supplier = mock_supplier(cuenta_corriente=Decimal('0'))
        movement = _create(service, supplier, EmptyMovementType.LOAD, (10, 4000))

        service.delete_movement(movement.id)

        deletion = _movements(service)[-1]
        assert _summary(deletion) == (
            AccountMovementType.EMPTIES_DELETE, Decimal('40000'), Decimal('-40000'), Decimal('0'),
        )
        assert deletion.origin == {'movimiento_vacio': movement}

