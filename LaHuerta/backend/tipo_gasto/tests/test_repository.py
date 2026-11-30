import pytest
from django.db import IntegrityError

from tipo_gasto.models import TipoGasto
from tipo_gasto.repositories import ExpenseTypeRepository
from core.tests.factories import make_expense_type


@pytest.mark.django_db
class TestExpenseTypeRepository:
    def setup_method(self):
        self.repository = ExpenseTypeRepository()

    # ------------------------- GET ALL -------------------------
    def test_get_all_expense_types_returns_list(self):
        make_expense_type(descripcion="Fletes")
        make_expense_type(descripcion="Luz")

        result = self.repository.get_all_expense_types()

        assert result.count() == 2

    def test_get_all_expense_types_empty(self):
        result = self.repository.get_all_expense_types()

        assert result.count() == 0

    # ------------------------- GET BY ID -----------------------
    def test_get_expense_type_by_id_ok(self):
        item = make_expense_type(descripcion="Fletes")

        result = self.repository.get_expense_type_by_id(item.id)

        assert result is not None
        assert result.id == item.id
        assert result.descripcion == "Fletes"

    def test_get_expense_type_by_id_not_found_returns_none(self):
        result = self.repository.get_expense_type_by_id(9999)

        assert result is None

    # ------------------------- CREATE --------------------------
    def test_create_expense_type_ok(self):
        result = self.repository.create_expense_type({"descripcion": "Fletes"})

        assert result.id is not None
        assert result.descripcion == "Fletes"
        assert result.is_system is False
        assert TipoGasto.objects.count() == 1

    def test_create_expense_type_duplicate_description_raises(self):
        make_expense_type(descripcion="Fletes")

        with pytest.raises(IntegrityError):
            self.repository.create_expense_type({"descripcion": "Fletes"})

    # ------------------------- UPDATE --------------------------
    def test_modify_expense_type_ok(self):
        item = make_expense_type(descripcion="Old")

        updated = self.repository.modify_expense_type(item, {"descripcion": "New"})

        assert updated.descripcion == "New"
        item.refresh_from_db()
        assert item.descripcion == "New"

    # ------------------------- DELETE --------------------------
    def test_destroy_expense_type_ok(self):
        item = make_expense_type(descripcion="Eliminar")

        self.repository.destroy_expense_type(item)

        assert TipoGasto.objects.count() == 0
