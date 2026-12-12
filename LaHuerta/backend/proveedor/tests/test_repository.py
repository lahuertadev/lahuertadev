import pytest
from decimal import Decimal
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from contacto.models import Contacto
from proveedor.constants import AccountMovementType
from proveedor.models import Proveedor, MovimientoCuentaCorrienteProveedor
from proveedor.repositories import SupplierRepository, SupplierAccountRepository
from pago_compra.constants import PaymentState
from core.tests.factories import (
    DEFAULT_DATE,
    make_check,
    make_client_check_use,
    make_contact,
    make_own_check,
    make_own_check_use,
    make_supplier_account_movement,
    make_empty_movement,
    make_market,
    make_purchase,
    make_purchase_payment,
    make_supplier,
)


@pytest.mark.django_db
class TestSupplierRepository:
    def setup_method(self):
        self.repository = SupplierRepository()
        self.mercado = make_market(descripcion='Belgrano')

    def _make_supplier(self, nombre='Prov1', puesto=1, nave=None, nombre_fantasia='Fantasia', cuenta_corriente=Decimal('0.00')):
        return make_supplier(
            nombre=nombre,
            puesto=puesto,
            nave=nave,
            nombre_fantasia=nombre_fantasia,
            cuenta_corriente=cuenta_corriente,
            mercado=self.mercado,
        )

    # ------------------------- GET ALL -------------------------
    def test_get_all_returns_all(self):
        self._make_supplier('ProvA')
        self._make_supplier('ProvB')

        result = self.repository.get_all_suppliers()

        assert result.count() == 2

    def test_get_all_empty(self):
        result = self.repository.get_all_suppliers()
        assert result.count() == 0

    def test_get_all_filter_by_nombre(self):
        self._make_supplier('Juan')
        self._make_supplier('Pedro')

        result = self.repository.get_all_suppliers(searchQuery='Juan')

        assert result.count() == 1
        assert result.first().nombre == 'Juan'

    def test_get_all_filter_by_nombre_fantasia(self):
        self._make_supplier('Prov1', nombre_fantasia='Mercadito')
        self._make_supplier('Prov2', nombre_fantasia='OtraFantasia')

        result = self.repository.get_all_suppliers(searchQuery='Mercadito')

        assert result.count() == 1
        assert result.first().nombre_fantasia == 'Mercadito'

    def test_get_all_filter_by_mercado(self):
        otro_mercado = make_market(descripcion='Central')
        self._make_supplier('ProvBelg')
        make_supplier(
            nombre='ProvCent',
            puesto=2,
            nombre_fantasia='CF',
            cuenta_corriente=0,
            mercado=otro_mercado,
        )

        result = self.repository.get_all_suppliers(mercado='Belgrano')

        assert result.count() == 1
        assert result.first().nombre == 'ProvBelg'

    def test_get_all_no_match_returns_empty(self):
        self._make_supplier('Juan')

        result = self.repository.get_all_suppliers(searchQuery='ZZZ')

        assert result.count() == 0

    # ------------------------- GET BY ID -----------------------
    def test_get_supplier_by_id_ok(self):
        supplier = self._make_supplier()

        result = self.repository.get_supplier_by_id(supplier.id)

        assert result is not None
        assert result.id == supplier.id
        assert result.nombre == 'Prov1'

    def test_get_supplier_by_id_not_found_returns_none(self):
        result = self.repository.get_supplier_by_id(9999)
        assert result is None

    # ------------------------- CREATE --------------------------
    def test_create_supplier_ok(self):
        data = {
            'nombre': 'Nuevo',
            'puesto': 5,
            'nave': 2,
            'nombre_fantasia': 'NF',
            'mercado': self.mercado,
        }

        result = self.repository.create_supplier(data)

        assert result.id is not None
        assert result.nombre == 'Nuevo'
        assert Proveedor.objects.count() == 1

    def test_create_supplier_con_saldo_inicial(self):
        data = {
            'nombre': 'Nuevo',
            'puesto': 5,
            'nombre_fantasia': 'NF',
            'mercado': self.mercado,
            'cuenta_corriente': Decimal('9999.00'),
        }

        result = self.repository.create_supplier(data)

        assert result.cuenta_corriente == Decimal('9999.00')

    def test_create_supplier_sin_cuenta_corriente_default_cero(self):
        data = {
            'nombre': 'Nuevo',
            'puesto': 5,
            'nombre_fantasia': 'NF',
            'mercado': self.mercado,
        }

        result = self.repository.create_supplier(data)

        assert result.cuenta_corriente == Decimal('0.00')

    # ------------------------- MODIFY --------------------------
    def test_modify_supplier_ok(self):
        supplier = self._make_supplier('Original')

        updated = self.repository.modify_supplier(supplier, {
            'nombre': 'Modificado',
            'puesto': 3,
            'nombre_fantasia': 'NuevoFantasia',
            'mercado': self.mercado,
        })

        assert updated.nombre == 'Modificado'
        supplier.refresh_from_db()
        assert supplier.nombre == 'Modificado'
        assert supplier.puesto == 3

    def test_modify_supplier_actualiza_cuenta_corriente(self):
        supplier = self._make_supplier(cuenta_corriente=Decimal('0.00'))

        self.repository.modify_supplier(supplier, {'cuenta_corriente': Decimal('9999.00')})

        supplier.refresh_from_db()
        assert supplier.cuenta_corriente == Decimal('9999.00')

    def test_modify_supplier_acepta_saldo_negativo(self):
        supplier = self._make_supplier(cuenta_corriente=Decimal('0.00'))

        self.repository.modify_supplier(supplier, {'cuenta_corriente': Decimal('-5000.00')})

        supplier.refresh_from_db()
        assert supplier.cuenta_corriente == Decimal('-5000.00')

    # ------------------------- DELETE --------------------------
    def test_delete_supplier_ok(self):
        supplier = self._make_supplier()

        self.repository.delete_supplier(supplier)

        assert Proveedor.objects.count() == 0

    def test_delete_supplier_deletes_its_contacts(self):
        supplier = self._make_supplier()
        make_contact(proveedor=supplier, numero='1155551234')

        self.repository.delete_supplier(supplier)

        assert Contacto.objects.count() == 0

    def test_delete_supplier_with_purchase_is_protected(self):
        supplier = self._make_supplier()
        make_purchase(proveedor=supplier)

        with pytest.raises(ProtectedError):
            self.repository.delete_supplier(supplier)

        assert Proveedor.objects.filter(id=supplier.id).exists()

    def test_delete_supplier_with_payment_is_protected(self):
        supplier = self._make_supplier()
        make_purchase_payment(proveedor=supplier, compra=None)

        with pytest.raises(ProtectedError):
            self.repository.delete_supplier(supplier)

        assert Proveedor.objects.filter(id=supplier.id).exists()

    def test_delete_supplier_with_empty_movement_is_protected(self):
        supplier = self._make_supplier()
        make_empty_movement(proveedor=supplier)

        with pytest.raises(ProtectedError):
            self.repository.delete_supplier(supplier)

        assert Proveedor.objects.filter(id=supplier.id).exists()

    # ------------------------- RELATED RECORDS -----------------
    def test_get_related_records_without_records_returns_empty(self):
        supplier = self._make_supplier()

        assert self.repository.get_related_records(supplier) == []

    def test_get_related_records_ignores_contacts(self):
        supplier = self._make_supplier()
        make_contact(proveedor=supplier, numero='1155551234')

        assert self.repository.get_related_records(supplier) == []

    def test_get_related_records_with_purchase(self):
        supplier = self._make_supplier()
        make_purchase(proveedor=supplier)

        assert self.repository.get_related_records(supplier) == ['compras']

    def test_get_related_records_with_payment(self):
        supplier = self._make_supplier()
        make_purchase_payment(proveedor=supplier, compra=None)

        assert self.repository.get_related_records(supplier) == ['pagos']

    def test_get_related_records_with_empty_movement(self):
        supplier = self._make_supplier()
        make_empty_movement(proveedor=supplier)

        assert self.repository.get_related_records(supplier) == ['movimientos de vacíos']

    def test_get_related_records_with_all_records(self):
        supplier = self._make_supplier()
        purchase = make_purchase(proveedor=supplier)
        make_purchase_payment(proveedor=supplier, compra=purchase)
        make_empty_movement(proveedor=supplier)

        assert self.repository.get_related_records(supplier) == ['compras', 'pagos', 'movimientos de vacíos']

    def test_get_related_records_ignores_other_suppliers(self):
        supplier = self._make_supplier('Prov1')
        other_supplier = self._make_supplier('Prov2', puesto=2)
        purchase = make_purchase(proveedor=other_supplier)
        make_purchase_payment(proveedor=other_supplier, compra=purchase)
        make_empty_movement(proveedor=other_supplier)

        assert self.repository.get_related_records(supplier) == []

    # ------------------------- CONTACTOS -----------------------
    def test_get_all_includes_contacts(self):
        supplier = self._make_supplier()
        make_contact(proveedor=supplier, numero='1155551234', descripcion='Puesto')

        result = list(self.repository.get_all_suppliers())

        assert [contact.numero for contact in result[0].contactos.all()] == ['1155551234']


@pytest.mark.django_db
class TestSupplierAccountRepository:
    def setup_method(self):
        self.repository = SupplierAccountRepository()

    # ------------------------- SALDO ---------------------------
    def test_lock_balance_trae_el_saldo_guardado(self):
        supplier = make_supplier(cuenta_corriente=Decimal('300.00'))
        Proveedor.objects.filter(pk=supplier.pk).update(cuenta_corriente=Decimal('900.00'))

        self.repository.lock_balance(supplier)

        assert supplier.cuenta_corriente == Decimal('900.00')

    def test_save_balance_guarda_solo_la_cuenta_corriente(self):
        supplier = make_supplier(nombre='Prov1')
        supplier.cuenta_corriente = Decimal('500.00')
        supplier.nombre = 'CambioNoGuardado'

        result = self.repository.save_balance(supplier)

        supplier.refresh_from_db()
        assert supplier.cuenta_corriente == Decimal('500.00')
        assert supplier.nombre == 'Prov1'
        assert result.id == supplier.id

    # ------------------------- CREATE --------------------------
    def test_create_movement_guarda_los_saldos_y_el_origen(self):
        buy = make_purchase()

        movement = self.repository.create_movement(
            buy.proveedor, AccountMovementType.PURCHASE, Decimal('1000.00'), Decimal('200.00'),
            Decimal('1200.00'), buy.fecha, compra=buy,
        )

        movement.refresh_from_db()
        assert movement.proveedor_id == buy.proveedor_id
        assert movement.tipo == AccountMovementType.PURCHASE
        assert (movement.saldo_anterior, movement.importe, movement.saldo_posterior) == (
            Decimal('200.00'), Decimal('1000.00'), Decimal('1200.00'),
        )
        assert movement.compra_id == buy.id
        assert movement.fecha_hora_carga is not None

    def test_create_movement_sin_origen(self):
        supplier = make_supplier()

        movement = self.repository.create_movement(
            supplier, AccountMovementType.INITIAL_BALANCE, Decimal('50.00'), Decimal('0'), Decimal('50.00'),
            DEFAULT_DATE,
        )

        assert movement.compra_id is None and movement.pago_compra_id is None

    def test_no_permite_dos_origenes(self):
        buy = make_purchase()
        payment = make_purchase_payment(proveedor=buy.proveedor, compra=buy)

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                make_supplier_account_movement(proveedor=buy.proveedor, compra=buy, pago_compra=payment)

    def test_no_permite_un_saldo_posterior_que_no_cierra(self):
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                make_supplier_account_movement(
                    saldo_anterior=Decimal('100.00'), importe=Decimal('50.00'), saldo_posterior=Decimal('120.00'),
                )

    def test_eliminar_un_vale_de_vacios_deja_sus_movimientos_sin_origen(self):
        empty_movement = make_empty_movement()
        movement = make_supplier_account_movement(
            proveedor=empty_movement.proveedor, tipo=AccountMovementType.EMPTIES_LOAD,
            movimiento_vacio=empty_movement,
        )

        empty_movement.delete()

        movement.refresh_from_db()
        assert movement.movimiento_vacio_id is None

    # ------------------------- GET BY BUY ----------------------
    def test_get_by_buy_trae_los_de_la_compra_en_orden(self):
        buy = make_purchase()
        other = make_purchase(proveedor=buy.proveedor)
        first = make_supplier_account_movement(proveedor=buy.proveedor, tipo=AccountMovementType.PURCHASE, compra=buy)
        make_supplier_account_movement(proveedor=buy.proveedor, tipo=AccountMovementType.PURCHASE, compra=other)
        second = make_supplier_account_movement(
            proveedor=buy.proveedor, tipo=AccountMovementType.PURCHASE_CANCEL, importe=Decimal('-1000.00'),
            saldo_anterior=Decimal('1000.00'), compra=buy,
        )

        assert list(self.repository.get_by_buy(buy)) == [first, second]

    # ------------------------- GET BY PAYMENT ------------------
    def _payment_movement(self, payment, movement_type, amount):
        return make_supplier_account_movement(
            proveedor=payment.proveedor, tipo=movement_type, importe=amount, pago_compra=payment,
        )

    def test_get_by_purchase_payment_incluye_los_rechazos_de_sus_cheques(self):
        check = make_check(importe=Decimal('400.00'))
        own_check = make_own_check(importe=Decimal('250.00'))
        payment = make_purchase_payment(importe_abonado=Decimal('650.00'), compra=None)
        make_client_check_use(pago_compra=payment, cheque=check)
        make_own_check_use(pago_compra=payment, cheque_propio=own_check, importe=own_check.importe)
        created = self._payment_movement(payment, AccountMovementType.PAYMENT, Decimal('-650.00'))
        client_rejection = make_supplier_account_movement(
            proveedor=payment.proveedor, tipo=AccountMovementType.CLIENT_CHECK_REJECTED,
            importe=Decimal('400.00'), cheque=check,
        )
        own_rejection = make_supplier_account_movement(
            proveedor=payment.proveedor, tipo=AccountMovementType.OWN_CHECK_REJECTED,
            importe=Decimal('250.00'), cheque_propio=own_check,
        )
        other_payment = make_purchase_payment(proveedor=payment.proveedor, compra=None)
        self._payment_movement(other_payment, AccountMovementType.PAYMENT, Decimal('-1000.00'))

        assert list(self.repository.get_by_purchase_payment(payment)) == [created, client_rejection, own_rejection]

    def test_get_by_purchase_payment_anulado_no_trae_lo_que_le_pasa_al_cheque_en_otro_pago(self):
        # El cheque se usó en el pago, el pago se anuló y el cheque se volvió a usar en otro pago,
        # donde lo rechazaron: el rechazo es del otro pago.
        check = make_check(importe=Decimal('400.00'))
        cancelled = make_purchase_payment(importe_abonado=Decimal('400.00'), compra=None)
        make_client_check_use(pago_compra=cancelled, cheque=check)
        created = self._payment_movement(cancelled, AccountMovementType.PAYMENT, Decimal('-400.00'))
        cancellation = self._payment_movement(cancelled, AccountMovementType.PAYMENT_CANCEL, Decimal('400.00'))
        cancelled.estado_pago = PaymentState.ANULADO
        cancelled.save()

        reused_in = make_purchase_payment(proveedor=cancelled.proveedor, importe_abonado=Decimal('400.00'), compra=None)
        make_client_check_use(pago_compra=reused_in, cheque=check)
        reused_created = self._payment_movement(reused_in, AccountMovementType.PAYMENT, Decimal('-400.00'))
        rejection = make_supplier_account_movement(
            proveedor=cancelled.proveedor, tipo=AccountMovementType.CLIENT_CHECK_REJECTED,
            importe=Decimal('400.00'), cheque=check,
        )

        assert list(self.repository.get_by_purchase_payment(cancelled)) == [created, cancellation]
        assert list(self.repository.get_by_purchase_payment(reused_in)) == [reused_created, rejection]

    def test_get_by_purchase_payment_anulado_conserva_los_rechazos_anteriores_a_la_anulacion(self):
        check = make_check(importe=Decimal('400.00'))
        payment = make_purchase_payment(importe_abonado=Decimal('1000.00'), compra=None)
        make_client_check_use(pago_compra=payment, cheque=check)
        created = self._payment_movement(payment, AccountMovementType.PAYMENT, Decimal('-1000.00'))
        rejection = make_supplier_account_movement(
            proveedor=payment.proveedor, tipo=AccountMovementType.CLIENT_CHECK_REJECTED,
            importe=Decimal('400.00'), cheque=check,
        )
        cancellation = self._payment_movement(payment, AccountMovementType.PAYMENT_CANCEL, Decimal('600.00'))
        payment.estado_pago = PaymentState.ANULADO
        payment.save()

        assert list(self.repository.get_by_purchase_payment(payment)) == [created, rejection, cancellation]

    def test_get_by_purchase_payment_anulado_sin_movimientos_registrados_no_trae_movimientos_de_cheques(self):
        check = make_check(importe=Decimal('400.00'))
        payment = make_purchase_payment(
            importe_abonado=Decimal('400.00'), compra=None, estado_pago=PaymentState.ANULADO,
        )
        make_client_check_use(pago_compra=payment, cheque=check)
        make_supplier_account_movement(
            proveedor=payment.proveedor, tipo=AccountMovementType.CLIENT_CHECK_REJECTED,
            importe=Decimal('400.00'), cheque=check,
        )

        assert list(self.repository.get_by_purchase_payment(payment)) == []

    def test_get_by_purchase_payment_con_dos_cheques_rechazados_trae_un_movimiento_por_cheque(self):
        first = make_check(importe=Decimal('400.00'))
        second = make_check(importe=Decimal('250.00'))
        payment = make_purchase_payment(importe_abonado=Decimal('650.00'), compra=None)
        make_client_check_use(pago_compra=payment, cheque=first)
        make_client_check_use(pago_compra=payment, cheque=second)
        rejections = [
            make_supplier_account_movement(
                proveedor=payment.proveedor, tipo=AccountMovementType.CLIENT_CHECK_REJECTED,
                importe=check.importe, cheque=check,
            )
            for check in (first, second)
        ]

        assert list(self.repository.get_by_purchase_payment(payment)) == rejections
