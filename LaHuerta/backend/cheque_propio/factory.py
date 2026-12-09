from pago_compra.repositories import PurchasePaymentRepository
from proveedor.factory import build_supplier_account_service
from .repositories import OwnCheckRepository
from .service import OwnCheckService


def build_own_check_service(own_check_repository=None):
    own_check_repository = own_check_repository or OwnCheckRepository()
    payment_repository = PurchasePaymentRepository()

    return OwnCheckService(
        own_check_repository=own_check_repository,
        payment_repository=payment_repository,
        account_service=build_supplier_account_service(),
    )
