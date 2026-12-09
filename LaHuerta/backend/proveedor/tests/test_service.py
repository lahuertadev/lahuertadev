import datetime
from decimal import Decimal
from unittest.mock import Mock

import pytest

from core.tests.factories import make_purchase, make_supplier
from core.tests.mocks import mock_purchase, mock_supplier
from proveedor.constants import AccountMovementType
from proveedor.models import MovimientoCuentaCorrienteProveedor
from proveedor.repositories import SupplierAccountRepository
from proveedor.exceptions import SupplierHasRelatedRecordsException
from proveedor.service import SupplierAccountService, SupplierService
from proveedor.tests.fakes import make_account_service

DATE = datetime.date(2026, 12, 1)


def test_record_movement_suma_el_importe_y_guarda_el_saldo_antes_y_despues():
    service, repo = make_account_service()
    supplier = mock_supplier(cuenta_corriente=Decimal('3730000.00'))
    buy = mock_purchase(proveedor=supplier)

    movement = service.record_movement(supplier, AccountMovementType.PURCHASE, Decimal('450000.00'), DATE, compra=buy)

    assert supplier.cuenta_corriente == Decimal('4180000.00')
    assert repo.updated == [Decimal('4180000.00')]
    assert movement.tipo == AccountMovementType.PURCHASE
    assert (movement.saldo_anterior, movement.importe, movement.saldo_posterior) == (
        Decimal('3730000.00'), Decimal('450000.00'), Decimal('4180000.00'),
    )
    assert movement.fecha == DATE
    assert movement.origin == {'compra': buy}


def test_record_movement_con_importe_negativo_baja_la_cuenta():
    service, _ = make_account_service()
    supplier = mock_supplier(cuenta_corriente=Decimal('3730000.00'))

    movement = service.record_movement(supplier, AccountMovementType.PAYMENT, Decimal('-1000000.00'), DATE)

    assert supplier.cuenta_corriente == Decimal('2730000.00')
    assert movement.saldo_posterior == Decimal('2730000.00')


def test_record_movement_en_cero_no_mueve_la_cuenta_ni_registra():
    service, repo = make_account_service()
    supplier = mock_supplier(cuenta_corriente=Decimal('100.00'))

    assert service.record_movement(supplier, AccountMovementType.PAYMENT_EDIT, Decimal('0'), DATE) is None
    assert supplier.cuenta_corriente == Decimal('100.00')
    assert repo.updated == [] and repo.movements == []


def test_record_movement_parte_del_saldo_bloqueado_y_no_del_que_traia_el_proveedor():
    # Otra operación movió la cuenta mientras tanto: el saldo anterior es el de la base.
    repo = Mock()
    repo.lock_balance.side_effect = lambda supplier: setattr(supplier, 'cuenta_corriente', Decimal('500.00'))
    service = SupplierAccountService(repo)
    supplier = mock_supplier(cuenta_corriente=Decimal('100.00'))

    service.record_movement(supplier, AccountMovementType.PAYMENT, Decimal('-200.00'), DATE)

    repo.lock_balance.assert_called_once_with(supplier)
    repo.save_balance.assert_called_once_with(supplier)
    repo.create_movement.assert_called_once_with(
        supplier, AccountMovementType.PAYMENT, Decimal('-200.00'), Decimal('500.00'), Decimal('300.00'), DATE,
    )
    assert supplier.cuenta_corriente == Decimal('300.00')


@pytest.mark.django_db
def test_dos_operaciones_seguidas_encadenan_los_saldos():
    supplier = make_supplier(cuenta_corriente=Decimal('3730000.00'))
    buy = make_purchase(proveedor=supplier, importe=Decimal('450000.00'))
    service = SupplierAccountService(SupplierAccountRepository())

    first = service.record_movement(supplier, AccountMovementType.PAYMENT, Decimal('-1000000.00'), DATE)
    second = service.record_movement(supplier, AccountMovementType.PURCHASE, Decimal('450000.00'), DATE, compra=buy)

    supplier.refresh_from_db()
    assert supplier.cuenta_corriente == Decimal('3180000.00')
    assert (first.saldo_anterior, first.saldo_posterior) == (Decimal('3730000.00'), Decimal('2730000.00'))
    assert (second.saldo_anterior, second.saldo_posterior) == (Decimal('2730000.00'), Decimal('3180000.00'))
    assert MovimientoCuentaCorrienteProveedor.objects.filter(proveedor=supplier).count() == 2


@pytest.mark.django_db
def test_operaciones_con_instancias_distintas_del_mismo_proveedor_no_pisan_el_saldo():
    # Dos operaciones que cargaron al proveedor antes de que la otra guarde: cada una parte del
    # saldo de la base, no del que tenía en memoria.
    supplier = make_supplier(cuenta_corriente=Decimal('1000.00'))
    first_copy = type(supplier).objects.get(pk=supplier.pk)
    second_copy = type(supplier).objects.get(pk=supplier.pk)
    service = SupplierAccountService(SupplierAccountRepository())

    service.record_movement(first_copy, AccountMovementType.PURCHASE, Decimal('500.00'), DATE)
    movement = service.record_movement(second_copy, AccountMovementType.PAYMENT, Decimal('-200.00'), DATE)

    supplier.refresh_from_db()
    assert supplier.cuenta_corriente == Decimal('1300.00')
    assert (movement.saldo_anterior, movement.saldo_posterior) == (Decimal('1500.00'), Decimal('1300.00'))


# ── SupplierService ───────────────────────────────────────────────────────────

def _make_supplier_service(related_records=None):
    supplier_repository = Mock()
    supplier_repository.create_supplier.side_effect = lambda data: mock_supplier(cuenta_corriente=Decimal('0'), **data)
    supplier_repository.modify_supplier.side_effect = lambda supplier, data: supplier
    supplier_repository.get_related_records.return_value = related_records or []
    account_service, account_repo = make_account_service()
    service = SupplierService(
        supplier_repository=supplier_repository, contact_service=Mock(), account_service=account_service,
    )
    return service, account_repo


def test_create_supplier_sincroniza_los_contactos_y_registra_el_saldo_inicial():
    service, account_repo = _make_supplier_service()
    contacts = [{'numero': '1234567'}]

    supplier = service.create_supplier({
        'nombre': 'Prov', 'contactos': contacts, 'cuenta_corriente': Decimal('1500.00'),
    })

    service.supplier_repository.create_supplier.assert_called_once_with({'nombre': 'Prov'})
    service.contact_service.sync_contacts.assert_called_once_with('proveedor', supplier, contacts)
    [movement] = account_repo.movements
    assert (movement.tipo, movement.saldo_anterior, movement.importe, movement.saldo_posterior) == (
        AccountMovementType.INITIAL_BALANCE, Decimal('0'), Decimal('1500.00'), Decimal('1500.00'),
    )
    assert supplier.cuenta_corriente == Decimal('1500.00')


def test_create_supplier_sin_saldo_no_registra_movimiento():
    service, account_repo = _make_supplier_service()

    service.create_supplier({'nombre': 'Prov', 'contactos': []})

    assert account_repo.movements == []


def test_create_supplier_no_modifica_los_datos_recibidos():
    service, _ = _make_supplier_service()
    data = {'nombre': 'Prov', 'contactos': [], 'cuenta_corriente': Decimal('10.00')}

    service.create_supplier(data)

    assert data == {'nombre': 'Prov', 'contactos': [], 'cuenta_corriente': Decimal('10.00')}


def test_update_supplier_registra_el_ajuste_por_la_diferencia():
    service, account_repo = _make_supplier_service()
    supplier = mock_supplier(cuenta_corriente=Decimal('1000.00'))

    service.update_supplier(supplier, {'nombre': 'Nuevo', 'cuenta_corriente': Decimal('700.00')})

    service.supplier_repository.modify_supplier.assert_called_once_with(supplier, {'nombre': 'Nuevo'})
    [movement] = account_repo.movements
    assert (movement.tipo, movement.importe, movement.saldo_posterior) == (
        AccountMovementType.MANUAL_ADJUSTMENT, Decimal('-300.00'), Decimal('700.00'),
    )


def test_update_supplier_sin_contactos_ni_saldo_no_los_toca():
    service, account_repo = _make_supplier_service()

    service.update_supplier(mock_supplier(), {'nombre': 'Nuevo'})

    service.contact_service.sync_contacts.assert_not_called()
    assert account_repo.movements == []


def test_delete_supplier_sin_registros_lo_elimina():
    service, _ = _make_supplier_service()
    supplier = mock_supplier()

    service.delete_supplier(supplier)

    service.supplier_repository.delete_supplier.assert_called_once_with(supplier)


@pytest.mark.parametrize('records, expected', [
    (['compras'], 'tiene compras:'),
    (['compras', 'pagos'], 'tiene compras y pagos:'),
    (['compras', 'pagos', 'movimientos de vacíos'], 'tiene compras, pagos y movimientos de vacíos:'),
])
def test_delete_supplier_con_registros_lanza_excepcion_y_no_lo_elimina(records, expected):
    service, _ = _make_supplier_service(related_records=records)

    with pytest.raises(SupplierHasRelatedRecordsException, match=expected):
        service.delete_supplier(mock_supplier(nombre='Ricardo'))

    service.supplier_repository.delete_supplier.assert_not_called()
