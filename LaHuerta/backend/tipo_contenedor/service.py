from .interfaces import IContainerTypeRepository
from .exceptions import (
    ContainerEmptyRequirementLockedException,
    ContainerHasEmptyMovementsException,
    ContainerHasProductsException,
)
from producto.interfaces import IProductRepository
from movimiento_vacio.interfaces import IEmptyMovementRepository


class ContainerTypeService:

    def __init__(
        self,
        container_type_repository: IContainerTypeRepository,
        product_repository: IProductRepository,
        empty_movement_repository: IEmptyMovementRepository,
    ):
        self.container_type_repository = container_type_repository
        self.product_repository = product_repository
        self.empty_movement_repository = empty_movement_repository

    def update_container_type(self, container_type, data: dict):
        '''
        Modifica un tipo de contenedor. No deja de pedir vacío si ya tiene movimientos de vacíos.
        '''
        stops_requiring_empty = container_type.requiere_vacio and not data.get('requiere_vacio', True)
        if stops_requiring_empty and self.empty_movement_repository.verify_movements_with_container_type_id(container_type.id):
            raise ContainerEmptyRequirementLockedException(
                'No se puede dejar de pedir vacío: el tipo de contenedor tiene movimientos de vacíos.'
            )

        return self.container_type_repository.modify_container_type(container_type, data)

    def delete_container_type(self, container_type):
        '''
        Elimina un tipo de contenedor si no tiene productos ni movimientos de vacíos.
        '''
        if self.product_repository.verify_products_with_container_type_id(container_type.id):
            raise ContainerHasProductsException('El tipo de contenedor seleccionado tiene productos asociados')

        if self.empty_movement_repository.verify_movements_with_container_type_id(container_type.id):
            raise ContainerHasEmptyMovementsException('El tipo de contenedor seleccionado tiene movimientos de vacíos')

        self.container_type_repository.destroy_container_type(container_type)
