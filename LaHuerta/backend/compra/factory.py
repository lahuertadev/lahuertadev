from .repositories import BuyRepository
from .interfaces import IBuyRepository
from .service import BuyService

from compra_producto.repositories import BuyProductRepository
from compra_producto.interfaces import IBuyProductRepository

from proveedor.factory import build_supplier_account_service
from proveedor.service import SupplierAccountService


def build_buy_service(
    buy_repository: IBuyRepository | None = None,
    buy_product_repository: IBuyProductRepository | None = None,
    account_service: SupplierAccountService | None = None,
):
    buy_repository = buy_repository or BuyRepository()
    buy_product_repository = buy_product_repository or BuyProductRepository()
    account_service = account_service or build_supplier_account_service()

    return BuyService(
        buy_repository=buy_repository,
        buy_product_repository=buy_product_repository,
        account_service=account_service,
    )
