from .repositories import CheckRepository
from .service import CheckService
from cliente.repositories import ClientRepository
from proveedor.factory import build_supplier_account_service
from pago_compra.repositories import PurchasePaymentRepository
from pago_cliente.repositories import ClientPaymentRepository


def build_check_service(check_repository=None):
    check_repository = check_repository or CheckRepository()
    return CheckService(
        check_repository=check_repository,
        client_repository=ClientRepository(),
        account_service=build_supplier_account_service(),
        payment_repository=PurchasePaymentRepository(),
        client_payment_repository=ClientPaymentRepository(),
    )
