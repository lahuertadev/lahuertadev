class BuyNotFoundException(Exception):
    pass


class BuySupplierChangeBlockedException(Exception):
    pass


class BuyEditBlockedException(Exception):
    '''La compra no se puede editar (ej. está anulada).'''
    pass


class BuyCancelBlockedException(Exception):
    '''La compra no se puede anular (ej. ya está anulada).'''
    pass
