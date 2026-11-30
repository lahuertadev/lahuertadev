class ContainerHasProductsException(Exception):
    '''
    Lanzada cuando el tipo de contenedor tiene productos asociados.
    '''
    pass

class ContainerHasEmptyMovementsException(Exception):
    '''
    Lanzada cuando el tipo de contenedor tiene movimientos de vacíos.
    '''
    pass

class ContainerEmptyRequirementLockedException(Exception):
    '''
    Lanzada al dejar de pedir vacío en un tipo de contenedor que tiene movimientos de vacíos.
    '''
    pass

class ContainerNotFoundException(Exception):
    '''
    Lanzada cuando no se encuentra el tipo de contenedor.
    '''
    pass
