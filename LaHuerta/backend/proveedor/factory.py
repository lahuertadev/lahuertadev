from .interfaces import ISupplierAccountRepository, ISupplierRepository
from .repositories import SupplierAccountRepository, SupplierRepository
from .service import SupplierAccountService, SupplierService


def build_supplier_account_service(account_repository: ISupplierAccountRepository | None = None):
    return SupplierAccountService(account_repository or SupplierAccountRepository())


def build_supplier_service(supplier_repository: ISupplierRepository | None = None):
    from contacto.factory import build_contact_service

    return SupplierService(
        supplier_repository=supplier_repository or SupplierRepository(),
        contact_service=build_contact_service(),
        account_service=build_supplier_account_service(),
    )
