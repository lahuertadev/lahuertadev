from .models import Cliente, Direccion
from .interfaces import IClientRepository, IAddressRepository
from django.db import transaction
from django.db.models import Q
from .constants import ClientState


class ClientRepository(IClientRepository):

    def get_all_clients(self, cuit=None, searchQuery=None, address=None, state=None):
        queryset = Cliente.objects.select_related('direccion', 'direccion_entrega').prefetch_related('contactos')

        if cuit:
            queryset = queryset.filter(cuit__icontains=cuit)

        if searchQuery:
            queryset = queryset.filter(
                Q(razon_social__icontains=searchQuery) |
                Q(nombre_fantasia__icontains=searchQuery)
            )

        if address:
            queryset = queryset.filter(
                Q(direccion__direccion_formateada__icontains=address) |
                Q(direccion__localidad__icontains=address) |
                Q(direccion__partido__icontains=address)
            )

        if state:
            queryset = queryset.filter(estado=state == ClientState.ACTIVE)

        return queryset

    def get_client_by_id(self, id):
        return Cliente.objects.filter(id=id).first()

    def get_client_by_cuit(self, cuit):
        return Cliente.objects.filter(cuit=cuit).first()

    def create_client(self, data):
        client = Cliente(**data)
        client.save()
        return client

    def modify_client(self, client, data):
        for key, value in data.items():
            setattr(client, key, value)
        client.save()
        return client

    def delete_client(self, client):
        '''
        Elimina el cliente y sus direcciones.
        '''
        addresses = [address for address in (client.direccion, client.direccion_entrega) if address]
        with transaction.atomic():
            client.delete()
            for address in addresses:
                address.delete()

    def update_balance(self, client):
        '''
        Actualiza el balance de la cuenta corriente del cliente.
        Relacionado con factura y pago, está en sus servicios respectivos.
        '''
        client.save(update_fields=['cuenta_corriente'])
        return client


class AddressRepository(IAddressRepository):

    def create_address(self, data):
        return Direccion.objects.create(**data)

    def modify_address(self, address, data):
        for key, value in data.items():
            setattr(address, key, value)
        address.save()
        return address

    def delete_address(self, address):
        address.delete()
