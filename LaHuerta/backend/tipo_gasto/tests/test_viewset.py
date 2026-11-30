import pytest
from unittest.mock import Mock

from rest_framework.test import APIRequestFactory
from rest_framework.request import Request
from rest_framework.parsers import JSONParser

from tipo_gasto.views import ExpenseTypeViewSet
from tipo_gasto.interfaces import IExpenseTypeRepository
from tipo_gasto.factory import build_expense_type_service
from tipo_gasto.models import TipoGasto
from core.tests.factories import make_expense, make_expense_type
from core.tests.mocks import mock_expense_type


class FakeRepo(IExpenseTypeRepository):
    def __init__(self):
        self._items = {}

    def get_all_expense_types(self):
        return list(self._items.values())

    def get_expense_type_by_id(self, id):
        return self._items.get(int(id))

    def create_expense_type(self, data):
        new_id = 1 if not self._items else max(self._items.keys()) + 1
        obj = mock_expense_type(id=new_id, **data)
        self._items[new_id] = obj
        return obj

    def modify_expense_type(self, expense_type, data):
        expense_type.descripcion = data.get("descripcion", expense_type.descripcion)
        return expense_type

    def destroy_expense_type(self, expense_type):
        self._items.pop(int(expense_type.id), None)


@pytest.fixture
def factory():
    return APIRequestFactory()


def _build_viewset(repository, has_expenses=False):
    expense_repository = Mock()
    expense_repository.verify_expenses_with_expense_type_id.return_value = has_expenses
    service = build_expense_type_service(
        expense_type_repository=repository,
        expense_repository=expense_repository,
    )
    return ExpenseTypeViewSet(repository=repository, service=service)


@pytest.fixture
def viewset():
    return _build_viewset(FakeRepo())


def _request(factory, method, path, data=None):
    request = getattr(factory, method)(path, data, format="json")
    return Request(request, parsers=[JSONParser()])


# ------------------------- LIST ----------------------------
def test_list_empty(factory, viewset):
    response = viewset.list(_request(factory, "get", "/type_expense/"))

    assert response.status_code == 200
    assert response.data == []


def test_list_with_items(factory, viewset):
    viewset.repository.create_expense_type({"descripcion": "Fletes"})
    viewset.repository.create_expense_type({"descripcion": "Luz", "is_system": True})

    response = viewset.list(_request(factory, "get", "/type_expense/"))

    assert response.status_code == 200
    assert len(response.data) == 2
    assert response.data[1] == {"id": 2, "descripcion": "Luz", "is_system": True}


# ------------------------- RETRIEVE ------------------------
def test_retrieve_not_found(factory, viewset):
    response = viewset.retrieve(_request(factory, "get", "/type_expense/999/"), pk=999)

    assert response.status_code == 404


def test_retrieve_success(factory, viewset):
    created = viewset.repository.create_expense_type({"descripcion": "Fletes"})

    response = viewset.retrieve(_request(factory, "get", f"/type_expense/{created.id}/"), pk=created.id)

    assert response.status_code == 200
    assert response.data["descripcion"] == "Fletes"


# ------------------------- CREATE --------------------------
@pytest.mark.django_db
def test_create_success(factory, viewset):
    response = viewset.create(_request(factory, "post", "/type_expense/", {"descripcion": "Fletes"}))

    assert response.status_code == 201
    assert response.data["descripcion"] == "Fletes"
    assert response.data["is_system"] is False


@pytest.mark.django_db
def test_create_ignores_is_system(factory):
    viewset = ExpenseTypeViewSet()

    response = viewset.create(_request(factory, "post", "/type_expense/", {"descripcion": "Fletes", "is_system": True}))

    assert response.status_code == 201
    expense_type = TipoGasto.objects.get(id=response.data["id"])
    assert expense_type.is_system is False


@pytest.mark.django_db
def test_create_without_description_returns_bad_request(factory, viewset):
    response = viewset.create(_request(factory, "post", "/type_expense/", {"descripcion": ""}))

    assert response.status_code == 400
    assert "descripcion" in response.data


@pytest.mark.django_db
def test_create_duplicate_description_returns_bad_request(factory, viewset):
    make_expense_type(descripcion="Fletes")

    response = viewset.create(_request(factory, "post", "/type_expense/", {"descripcion": "Fletes"}))

    assert response.status_code == 400
    assert response.data["descripcion"] == ["Ya existe un tipo de gasto con esa descripción."]


# ------------------------- UPDATE --------------------------
@pytest.mark.django_db
def test_update_not_found(factory, viewset):
    response = viewset.update(_request(factory, "put", "/type_expense/999/", {"descripcion": "New"}), pk=999)

    assert response.status_code == 404


@pytest.mark.django_db
def test_update_success(factory, viewset):
    created = viewset.repository.create_expense_type({"descripcion": "Old"})

    response = viewset.update(_request(factory, "put", f"/type_expense/{created.id}/", {"descripcion": "New"}), pk=created.id)

    assert response.status_code == 200
    assert response.data["descripcion"] == "New"


@pytest.mark.django_db
def test_update_keeping_the_same_description_is_not_a_duplicate(factory):
    expense_type = make_expense_type(descripcion="Fletes")
    viewset = ExpenseTypeViewSet()

    response = viewset.update(_request(factory, "put", f"/type_expense/{expense_type.id}/", {"descripcion": "Fletes"}), pk=expense_type.id)

    assert response.status_code == 200


@pytest.mark.django_db
def test_update_to_another_description_returns_duplicate_error(factory):
    make_expense_type(descripcion="Luz")
    expense_type = make_expense_type(descripcion="Fletes")
    viewset = ExpenseTypeViewSet()

    response = viewset.update(_request(factory, "put", f"/type_expense/{expense_type.id}/", {"descripcion": "Luz"}), pk=expense_type.id)

    assert response.status_code == 400
    assert response.data["descripcion"] == ["Ya existe un tipo de gasto con esa descripción."]


@pytest.mark.django_db
def test_update_system_expense_type_returns_bad_request(factory, viewset):
    created = viewset.repository.create_expense_type({"descripcion": "Sueldos", "is_system": True})

    response = viewset.update(_request(factory, "put", f"/type_expense/{created.id}/", {"descripcion": "Otro"}), pk=created.id)

    assert response.status_code == 400
    assert "sistema" in response.data["error"]
    assert created.descripcion == "Sueldos"


@pytest.mark.django_db
def test_update_unexpected_error_returns_500(factory):
    repository = FakeRepo()
    created = repository.create_expense_type({"descripcion": "Old"})
    repository.modify_expense_type = Mock(side_effect=RuntimeError("boom"))
    viewset = _build_viewset(repository)

    response = viewset.update(_request(factory, "put", f"/type_expense/{created.id}/", {"descripcion": "New"}), pk=created.id)

    assert response.status_code == 500


# ------------------------- DELETE --------------------------
def test_destroy_not_found(factory, viewset):
    response = viewset.destroy(_request(factory, "delete", "/type_expense/999/"), pk=999)

    assert response.status_code == 404


def test_destroy_success(factory, viewset):
    created = viewset.repository.create_expense_type({"descripcion": "Fletes"})

    response = viewset.destroy(_request(factory, "delete", f"/type_expense/{created.id}/"), pk=created.id)

    assert response.status_code == 204
    assert viewset.repository.get_expense_type_by_id(created.id) is None


def test_destroy_system_expense_type_returns_bad_request(factory, viewset):
    created = viewset.repository.create_expense_type({"descripcion": "Sueldos", "is_system": True})

    response = viewset.destroy(_request(factory, "delete", f"/type_expense/{created.id}/"), pk=created.id)

    assert response.status_code == 400
    assert viewset.repository.get_expense_type_by_id(created.id) is not None


def test_destroy_with_expenses_returns_bad_request(factory):
    repository = FakeRepo()
    created = repository.create_expense_type({"descripcion": "Fletes"})
    viewset = _build_viewset(repository, has_expenses=True)

    response = viewset.destroy(_request(factory, "delete", f"/type_expense/{created.id}/"), pk=created.id)

    assert response.status_code == 400
    assert response.data["error"] == "El tipo de gasto seleccionado tiene gastos cargados"
    assert repository.get_expense_type_by_id(created.id) is not None


@pytest.mark.django_db
def test_destroy_with_expenses_keeps_the_expenses(factory):
    expense = make_expense()
    viewset = ExpenseTypeViewSet()

    response = viewset.destroy(_request(factory, "delete", f"/type_expense/{expense.tipo_gasto_id}/"), pk=expense.tipo_gasto_id)

    assert response.status_code == 400
    assert TipoGasto.objects.filter(id=expense.tipo_gasto_id).exists()
    expense.refresh_from_db()
