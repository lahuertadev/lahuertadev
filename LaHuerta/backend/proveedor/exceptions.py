class SupplierNotFoundException(Exception):
    '''
    Lanzada si no se encuentra el proveedor
    '''
    pass


class SupplierNameAlreadyExistsException(Exception):
    '''
    Lanzada si el nombre ya se encuentra registrado
    '''
    pass


class SupplierHasRelatedRecordsException(Exception):
    '''
    Lanzada al intentar eliminar un proveedor con compras, pagos o movimientos de vacíos
    '''
    pass
