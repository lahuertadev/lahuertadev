import pytest
from django.db import IntegrityError
from django.db.models import ProtectedError

from mercado.models import Mercado
from mercado.repositories import MarketRepository
from core.tests.factories import make_market, make_supplier
from proveedor.models import Proveedor


@pytest.mark.django_db
class TestMarketRepository:
    def setup_method(self):
        self.repository = MarketRepository()

    # ------------------------- GET ALL -------------------------
    def test_get_all_markets_returns_list(self):
        make_market(descripcion="Belgrano")
        make_market(descripcion="Central")

        result = self.repository.get_all_markets()

        assert result.count() == 2

    def test_get_all_markets_empty(self):
        result = self.repository.get_all_markets()
        assert result.count() == 0

    # ------------------------- GET BY ID -----------------------
    def test_get_market_by_id_ok(self):
        item = make_market(descripcion="Belgrano")

        result = self.repository.get_market_by_id(item.id)

        assert result is not None
        assert result.id == item.id
        assert result.descripcion == "Belgrano"

    def test_get_market_by_id_not_found_returns_none(self):
        result = self.repository.get_market_by_id(9999)
        assert result is None

    # ------------------------- CREATE --------------------------
    def test_create_market_ok(self):
        result = self.repository.create_market({"descripcion": "Central"})

        assert result.id is not None
        assert result.descripcion == "Central"
        assert Mercado.objects.count() == 1

    def test_create_market_duplicate_descripcion_raises(self):
        make_market(descripcion="Belgrano")
        with pytest.raises(IntegrityError):
            self.repository.create_market({"descripcion": "Belgrano"})

    # ------------------------- UPDATE --------------------------
    def test_modify_market_ok(self):
        item = make_market(descripcion="Old")

        updated = self.repository.modify_market(item, {"descripcion": "New"})

        assert updated.descripcion == "New"
        item.refresh_from_db()
        assert item.descripcion == "New"

    # ------------------------- DELETE --------------------------
    def test_delete_market_ok(self):
        item = make_market(descripcion="Eliminar")

        self.repository.delete_market(item)

        assert Mercado.objects.count() == 0

    def test_delete_market_with_suppliers_is_protected(self):
        market = make_market(descripcion="Con proveedores")
        supplier = make_supplier(mercado=market)

        with pytest.raises(ProtectedError):
            self.repository.delete_market(market)

        assert Mercado.objects.filter(id=market.id).exists()
        assert Proveedor.objects.filter(id=supplier.id).exists()

    # ------------------------- HAS SUPPLIERS -------------------
    def test_market_has_suppliers_true(self):
        market = make_market(descripcion="Central")
        make_supplier(mercado=market)

        assert self.repository.market_has_suppliers(market) is True

    def test_market_has_suppliers_false(self):
        market = make_market(descripcion="Vacio")
        make_supplier()

        assert self.repository.market_has_suppliers(market) is False

    # ------------------------- IS SYSTEM -----------------------
    def test_create_market_is_not_system_by_default(self):
        result = self.repository.create_market({"descripcion": "Nuevo"})

        assert result.is_system is False
