import pytest
from decimal import Decimal
from django.db.models import ProtectedError

from contacto.models import Contacto
from proveedor.models import Proveedor
from proveedor.repositories import SupplierRepository
from core.tests.factories import (
    make_contact,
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

    # ------------------------- UPDATE BALANCE ------------------
    def test_update_balance_persiste_cuenta_corriente(self):
        supplier = self._make_supplier()
        supplier.cuenta_corriente = Decimal('500.00')

        result = self.repository.update_balance(supplier)

        supplier.refresh_from_db()
        assert supplier.cuenta_corriente == Decimal('500.00')
        assert result.id == supplier.id

    def test_update_balance_no_modifica_otros_campos(self):
        supplier = self._make_supplier()
        supplier.cuenta_corriente = Decimal('100.00')
        supplier.nombre = 'CambioNoGuardado'

        self.repository.update_balance(supplier)

        supplier.refresh_from_db()
        assert supplier.nombre == 'Prov1'
