class MarketNotFoundException(Exception):
    pass


class MarketDescriptionAlreadyExistsException(Exception):
    pass


class MarketHasSuppliersException(Exception):
    '''
    Lanzada cuando el mercado tiene proveedores asociados.
    '''
    pass

