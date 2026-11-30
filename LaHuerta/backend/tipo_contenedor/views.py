import logging

from rest_framework.response import Response
from rest_framework import status
from rest_framework.viewsets import ViewSet
from .serializers import ContainerTypeSerializer
from .interfaces import IContainerTypeRepository
from .repositories import ContainerTypeRepository
from .exceptions import (
    ContainerEmptyRequirementLockedException,
    ContainerHasEmptyMovementsException,
    ContainerHasProductsException,
    ContainerNotFoundException
)
from .service import ContainerTypeService
from .factory import build_container_type_service
from core.mixins import SystemProtectedMixin
from core.exceptions import SystemEntityException

logger = logging.getLogger(__name__)


class ContainerTypeViewSet(SystemProtectedMixin, ViewSet):
    '''
    Gestión de Tipos de Contenedores
    '''

    def __init__(self, repository: IContainerTypeRepository = None, service: ContainerTypeService = None, **kwargs):
        super().__init__(**kwargs)
        self.repository = repository or ContainerTypeRepository()
        self.service = service or build_container_type_service(
            container_type_repository=self.repository
        )

    def list(self, request):
        '''
        Obtiene todos los tipos de contenedores.
        '''
        containers = self.repository.get_all_container_types()
        containers_serialized = ContainerTypeSerializer(containers, many=True)
        return Response(containers_serialized.data, status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        '''
        Obtiene un tipo de contenedor por ID.
        '''
        try:
            container_type = self.repository.get_container_by_id(pk)
            if not container_type:
                raise ContainerNotFoundException('El tipo de contenedor seleccionado no existe')

            container_serialized = ContainerTypeSerializer(container_type)
            return Response(container_serialized.data, status=status.HTTP_200_OK)
        except ContainerNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception:
            logger.exception('Error al obtener tipo de contenedor pk=%s', pk)
            return Response({'error': 'Ocurrió un error inesperado'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def create(self, request):
        '''
        Crea un nuevo tipo de contenedor
        '''
        serializer = ContainerTypeSerializer(data=request.data)

        if serializer.is_valid():
            try:
                container = self.repository.create_container_type(serializer.validated_data)
                container_serialized = ContainerTypeSerializer(container)
                return Response(container_serialized.data, status=status.HTTP_201_CREATED)
            except Exception as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, pk=None):
        '''
        Actualiza un tipo de contenedor
        '''
        try:
            container_type = self.repository.get_container_by_id(pk)
            if not container_type:
                raise ContainerNotFoundException('Tipo de contenedor no encontrado.')

            self._check_system_protected(container_type)

            serializer = ContainerTypeSerializer(container_type, data=request.data)
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

            container_type = self.service.update_container_type(container_type, serializer.validated_data)
            container_type_serialized = ContainerTypeSerializer(container_type)
            return Response(container_type_serialized.data, status=status.HTTP_200_OK)

        except (SystemEntityException, ContainerEmptyRequirementLockedException) as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except ContainerNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception:
            logger.exception('Error al actualizar tipo de contenedor pk=%s', pk)
            return Response({'error': 'Ocurrió un error inesperado'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, pk=None):
        '''
        Elimina un tipo de contenedor si no tiene productos ni movimientos de vacíos.
        '''
        try:
            container_type = self.repository.get_container_by_id(pk)

            if not container_type:
                raise ContainerNotFoundException('El tipo de contenedor seleccionado no existe')

            self._check_system_protected(container_type)

            self.service.delete_container_type(container_type)
            return Response({'message': 'Tipo de contenedor eliminado exitosamente'}, status=status.HTTP_204_NO_CONTENT)

        except (SystemEntityException, ContainerHasProductsException, ContainerHasEmptyMovementsException) as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except ContainerNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception:
            logger.exception('Error al eliminar tipo de contenedor pk=%s', pk)
            return Response({'error': 'Ocurrió un error inesperado'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
