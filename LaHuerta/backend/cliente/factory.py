from .repositories import AddressRepository
from .service import ClientAddressService


def build_address_service(address_repository=None):
    return ClientAddressService(address_repository=address_repository or AddressRepository())
