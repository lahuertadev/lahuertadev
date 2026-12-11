from .constants import ADDRESS_FIELDS


class ClientAddressService:
    '''
    Guarda las direcciones del cliente. Se llama dentro de la transacción que guarda al cliente.
    '''

    def __init__(self, address_repository):
        self.address_repository = address_repository

    def save_addresses(self, data, client=None):
        '''
        Crea o modifica cada dirección que llega y la pone en data en lugar de sus datos.
        Devuelve (data, direcciones a eliminar): la de entrega que llega en None se borra
        después de guardar al cliente, porque hasta entonces él la referencia.
        '''
        data = dict(data)
        unused_addresses = []
        for field in ADDRESS_FIELDS:
            if field not in data:
                continue
            current_address = getattr(client, field) if client else None
            address_data = data[field]
            if address_data is None:
                if current_address:
                    unused_addresses.append(current_address)
            elif current_address:
                data[field] = self.address_repository.modify_address(current_address, address_data)
            else:
                data[field] = self.address_repository.create_address(address_data)
        return data, unused_addresses

    def delete_addresses(self, addresses):
        for address in addresses:
            self.address_repository.delete_address(address)
