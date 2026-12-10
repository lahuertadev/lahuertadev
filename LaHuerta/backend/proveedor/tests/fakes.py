'''
Repositorio fake de cuenta corriente de proveedores, para usar con el SupplierAccountService real.
updated: saldos guardados, en orden; movements: movimientos registrados.
'''
from types import SimpleNamespace

from proveedor.service import SupplierAccountService


class FakeSupplierAccountRepo:

    def __init__(self):
        self.updated = []
        self.movements = []

    def lock_balance(self, supplier):
        return supplier

    def save_balance(self, supplier):
        self.updated.append(supplier.cuenta_corriente)
        return supplier

    def create_movement(self, supplier, movement_type, amount, previous_balance, new_balance, date, **origin):
        movement = SimpleNamespace(
            proveedor=supplier,
            tipo=movement_type,
            importe=amount,
            saldo_anterior=previous_balance,
            saldo_posterior=new_balance,
            fecha=date,
            origin=origin,
        )
        self.movements.append(movement)
        return movement

    def get_by_buy(self, buy):
        return [movement for movement in self.movements if movement.origin.get('compra') is buy]

    def get_by_purchase_payment(self, payment):
        return [movement for movement in self.movements if movement.origin.get('pago_compra') is payment]


def make_account_service():
    '''Servicio de cuenta corriente con el repositorio fake. Devuelve (service, repo).'''
    repo = FakeSupplierAccountRepo()
    return SupplierAccountService(repo), repo
