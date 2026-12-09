from .repositories import EmptyMovementRepository
from .interfaces import IEmptyMovementRepository
from .service import EmptyMovementService

from proveedor.factory import build_supplier_account_service
from proveedor.service import SupplierAccountService


def build_empty_movement_service(
    empty_movement_repository: IEmptyMovementRepository | None = None,
    account_service: SupplierAccountService | None = None,
):
    empty_movement_repository = empty_movement_repository or EmptyMovementRepository()
    account_service = account_service or build_supplier_account_service()

    return EmptyMovementService(
        empty_movement_repository=empty_movement_repository,
        account_service=account_service,
    )
