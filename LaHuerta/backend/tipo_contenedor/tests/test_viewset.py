import pytest
from unittest.mock import Mock

from rest_framework.test import APIRequestFactory
from rest_framework.request import Request
from rest_framework.parsers import JSONParser

from tipo_contenedor.views import ContainerTypeViewSet
from tipo_contenedor.interfaces import IContainerTypeRepository
from tipo_contenedor.factory import build_container_type_service
from core.tests.factories import make_container_type
from core.tests.mocks import mock_container_type


class FakeRepo(IContainerTypeRepository):
    def __init__(self):
        self._items = {}

    def get_all_container_types(self):
        return list(self._items.values())

    def get_container_by_id(self, id):
        return self._items.get(int(id))

    def create_container_type(self, data):
        new_id = 1 if not self._items else max(self._items.keys()) + 1
        obj = mock_container_type(id=new_id, **data)
        self._items[new_id] = obj
        return obj

    def modify_container_type(self, container_type, data):
        # El ViewSet valida existencia; si llega acá es porque ya existe.
        container_type.descripcion = data.get("descripcion", container_type.descripcion)
        container_type.abreviacion = data.get("abreviacion", container_type.abreviacion)
        if "requiere_vacio" in data:
            container_type.requiere_vacio = data["requiere_vacio"]
        return container_type

    def destroy_container_type(self, container_type):
        if not container_type:
            return
        self._items.pop(int(container_type.id), None)


@pytest.fixture
def factory():
    return APIRequestFactory()


def _build_viewset(repository, has_products=False, has_empty_movements=False):
    product_repository = Mock()
    product_repository.verify_products_with_container_type_id.return_value = has_products
    empty_movement_repository = Mock()
    empty_movement_repository.verify_movements_with_container_type_id.return_value = has_empty_movements
    service = build_container_type_service(
        container_type_repository=repository,
        product_repository=product_repository,
        empty_movement_repository=empty_movement_repository,
    )
    return ContainerTypeViewSet(repository=repository, service=service)


@pytest.fixture
def viewset():
    return _build_viewset(FakeRepo())


# ------------------------- LIST ----------------------------
def test_list_empty(factory, viewset):
    request = factory.get("/container_type/")
    drf_request = Request(request, parsers=[JSONParser()])
    response = viewset.list(drf_request)

    assert response.status_code == 200
    assert response.data == []


def test_list_with_items(factory, viewset):
    viewset.repository.create_container_type({"descripcion": "Cajon"})
    viewset.repository.create_container_type({"descripcion": "Jaula"})

    request = factory.get("/container_type/")
    drf_request = Request(request, parsers=[JSONParser()])
    response = viewset.list(drf_request)

    assert response.status_code == 200
    assert len(response.data) == 2


# ------------------------- RETRIEVE ------------------------
def test_retrieve_not_found(factory, viewset):
    request = factory.get("/container_type/999/")
    drf_request = Request(request, parsers=[JSONParser()])
    response = viewset.retrieve(drf_request, pk=999)

    assert response.status_code == 404


def test_retrieve_success(factory, viewset):
    created = viewset.repository.create_container_type({"descripcion": "Bolsa"})

    request = factory.get(f"/container_type/{created.id}/")
    drf_request = Request(request, parsers=[JSONParser()])
    response = viewset.retrieve(drf_request, pk=created.id)

    assert response.status_code == 200
    assert response.data["descripcion"] == "Bolsa"


# ------------------------- CREATE --------------------------
@pytest.mark.django_db
def test_create_success(factory, viewset):
    request = factory.post("/container_type/", {"descripcion": "Pallet", "abreviacion": "pal", "requiere_vacio": False}, format="json")
    drf_request = Request(request, parsers=[JSONParser()])
    response = viewset.create(drf_request)

    assert response.status_code == 201
    assert response.data["descripcion"] == "Pallet"
    assert response.data["abreviacion"] == "pal"
    assert response.data["requiere_vacio"] is False


@pytest.mark.django_db
def test_create_without_abbreviation_returns_bad_request(factory, viewset):
    request = factory.post("/container_type/", {"descripcion": "Pallet"}, format="json")
    drf_request = Request(request, parsers=[JSONParser()])
    response = viewset.create(drf_request)

    assert response.status_code == 400
    assert "abreviacion" in response.data


@pytest.mark.django_db
def test_create_validation_error(factory, viewset):
    request = factory.post("/container_type/", {"descripcion": ""}, format="json")
    drf_request = Request(request, parsers=[JSONParser()])
    response = viewset.create(drf_request)

    assert response.status_code == 400
    assert "descripcion" in response.data


@pytest.mark.django_db
def test_create_duplicate_description_returns_bad_request(factory, viewset):
    make_container_type(descripcion="Cajon")

    request = factory.post("/container_type/", {"descripcion": "Cajon", "abreviacion": "caj"}, format="json")
    drf_request = Request(request, parsers=[JSONParser()])
    response = viewset.create(drf_request)

    assert response.status_code == 400
    assert response.data["descripcion"] == ["Ya existe un tipo de contenedor con esa descripción."]


# ------------------------- UPDATE --------------------------
@pytest.mark.django_db
def test_update_not_found(factory, viewset):
    request = factory.put("/container_type/999/", {"descripcion": "New"}, format="json")
    drf_request = Request(request, parsers=[JSONParser()])
    response = viewset.update(drf_request, pk=999)

    assert response.status_code == 404


@pytest.mark.django_db
def test_update_success(factory, viewset):
    created = viewset.repository.create_container_type({"descripcion": "Old"})

    request = factory.put(f"/container_type/{created.id}/", {"descripcion": "New", "abreviacion": "new"}, format="json")
    drf_request = Request(request, parsers=[JSONParser()])
    response = viewset.update(drf_request, pk=created.id)

    assert response.status_code == 200
    assert response.data["descripcion"] == "New"
    assert response.data["abreviacion"] == "new"


def _put(factory, viewset, container_type_id, data):
    request = factory.put(f"/container_type/{container_type_id}/", data, format="json")
    drf_request = Request(request, parsers=[JSONParser()])
    return viewset.update(drf_request, pk=container_type_id)


@pytest.mark.django_db
def test_update_keeping_the_same_description_is_not_a_duplicate(factory):
    container_type = make_container_type(descripcion="Cajón", abreviacion="c")
    viewset = ContainerTypeViewSet()

    response = _put(factory, viewset, container_type.id, {"descripcion": "Cajón", "abreviacion": "caj"})

    assert response.status_code == 200
    container_type.refresh_from_db()
    assert container_type.abreviacion == "caj"


@pytest.mark.django_db
def test_update_to_another_description_returns_duplicate_error(factory):
    make_container_type(descripcion="Bolsa")
    container_type = make_container_type(descripcion="Cajón")
    viewset = ContainerTypeViewSet()

    response = _put(factory, viewset, container_type.id, {"descripcion": "Bolsa", "abreviacion": "bol"})

    assert response.status_code == 400
    assert response.data["descripcion"] == ["Ya existe un tipo de contenedor con esa descripción."]


@pytest.mark.django_db
def test_update_system_record_is_blocked(factory, viewset):
    viewset.repository._items[1] = mock_container_type(id=1, descripcion="Cajón", is_system=True)

    response = _put(factory, viewset, 1, {"descripcion": "Cajones", "abreviacion": "caj"})

    assert response.status_code == 400
    assert "sistema" in response.data["error"]


@pytest.mark.django_db
def test_update_stop_requiring_empty_with_movements_is_blocked(factory):
    viewset = _build_viewset(FakeRepo(), has_empty_movements=True)
    viewset.repository._items[1] = mock_container_type(id=1, descripcion="Jaula", requiere_vacio=True)

    response = _put(factory, viewset, 1, {"descripcion": "Jaula", "abreviacion": "jau", "requiere_vacio": False})

    assert response.status_code == 400
    assert "movimientos de vacíos" in response.data["error"]
    assert viewset.repository._items[1].requiere_vacio is True


@pytest.mark.django_db
def test_update_stop_requiring_empty_without_movements_is_allowed(factory, viewset):
    viewset.repository._items[1] = mock_container_type(id=1, descripcion="Jaula", requiere_vacio=True)

    response = _put(factory, viewset, 1, {"descripcion": "Jaula", "abreviacion": "jau", "requiere_vacio": False})

    assert response.status_code == 200
    assert response.data["requiere_vacio"] is False


# ------------------------- DELETE --------------------------
def _delete(factory, viewset, container_type_id):
    request = factory.delete(f"/container_type/{container_type_id}/")
    drf_request = Request(request, parsers=[JSONParser()])
    return viewset.destroy(drf_request, pk=container_type_id)


def test_delete_not_found(factory, viewset):
    response = _delete(factory, viewset, 999)

    assert response.status_code == 404


def test_delete_blocked_by_products(factory):
    viewset = _build_viewset(FakeRepo(), has_products=True)
    created = viewset.repository.create_container_type({"descripcion": "NoEliminar"})

    response = _delete(factory, viewset, created.id)

    assert response.status_code == 400
    assert "productos asociados" in response.data["error"].lower()
    assert created.id in viewset.repository._items


def test_delete_blocked_by_empty_movements(factory):
    viewset = _build_viewset(FakeRepo(), has_empty_movements=True)
    created = viewset.repository.create_container_type({"descripcion": "Jaula"})

    response = _delete(factory, viewset, created.id)

    assert response.status_code == 400
    assert "movimientos de vacíos" in response.data["error"]
    assert created.id in viewset.repository._items


def test_delete_success(factory, viewset):
    created = viewset.repository.create_container_type({"descripcion": "Eliminar"})

    response = _delete(factory, viewset, created.id)

    assert response.status_code == 204
    assert created.id not in viewset.repository._items


def test_delete_system_record_is_blocked(factory, viewset):
    viewset.repository._items[1] = mock_container_type(id=1, descripcion="Cajón", is_system=True)

    response = _delete(factory, viewset, 1)

    assert response.status_code == 400
    assert 1 in viewset.repository._items


def test_urls_module_imports():
    import tipo_contenedor.urls  # noqa: F401

