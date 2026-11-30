from .models import TipoContenedor
from .interfaces import IContainerTypeRepository

class ContainerTypeRepository(IContainerTypeRepository):
    
    def get_all_container_types(self):
        return TipoContenedor.objects.all()
    
    def get_container_by_id(self, id):
        container = TipoContenedor.objects.filter(id=id).first()
        return container
    
    def create_container_type(self, data):
        container = TipoContenedor(**data)
        container.save()
        return container
    
    def modify_container_type(self, container_type, data):
        container_type.descripcion = data.get('descripcion', container_type.descripcion)
        container_type.abreviacion = data.get('abreviacion', container_type.abreviacion)
        if 'requiere_vacio' in data:
            container_type.requiere_vacio = data['requiere_vacio']
        container_type.save()
        return container_type

    def destroy_container_type(self, container_type):
        container_type.delete()
