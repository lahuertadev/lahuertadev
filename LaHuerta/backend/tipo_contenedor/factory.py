from .repositories import ContainerTypeRepository
from .interfaces import IContainerTypeRepository
from .service import ContainerTypeService

from producto.repositories import ProductRepository
from producto.interfaces import IProductRepository
from movimiento_vacio.repositories import EmptyMovementRepository
from movimiento_vacio.interfaces import IEmptyMovementRepository


def build_container_type_service(
    container_type_repository: IContainerTypeRepository | None = None,
    product_repository: IProductRepository | None = None,
    empty_movement_repository: IEmptyMovementRepository | None = None,
):
    container_type_repository = container_type_repository or ContainerTypeRepository()
    product_repository = product_repository or ProductRepository()
    empty_movement_repository = empty_movement_repository or EmptyMovementRepository()

    return ContainerTypeService(
        container_type_repository=container_type_repository,
        product_repository=product_repository,
        empty_movement_repository=empty_movement_repository,
    )
