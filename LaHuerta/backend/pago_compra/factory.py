def build_purchase_payment_service():
    from .repositories import PurchasePaymentRepository
    from cheque.repositories import CheckRepository
    from cheque.service import CheckService
    from cheque_propio.repositories import OwnCheckRepository
    from proveedor.factory import build_supplier_account_service
    from .service import PurchasePaymentService

    check_repo = CheckRepository()
    check_service = CheckService(check_repo)
    own_check_repo = OwnCheckRepository()
    payment_repo = PurchasePaymentRepository()

    return PurchasePaymentService(payment_repo, check_repo, check_service, build_supplier_account_service(), own_check_repo)
