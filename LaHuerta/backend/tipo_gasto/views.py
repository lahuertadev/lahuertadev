import logging

from rest_framework.response import Response
from rest_framework import status
from rest_framework.viewsets import ViewSet
from .serializers import ExpenseTypeSerializer
from .interfaces import IExpenseTypeRepository
from .repositories import ExpenseTypeRepository
from .exceptions import ExpenseTypeHasExpensesException, ExpenseTypeNotFoundException
from .service import ExpenseTypeService
from .factory import build_expense_type_service
from core.mixins import SystemProtectedMixin
from core.exceptions import SystemEntityException

logger = logging.getLogger(__name__)


class ExpenseTypeViewSet(SystemProtectedMixin, ViewSet):
    '''
    Gestión de Tipos de Gasto
    '''

    def __init__(self, repository: IExpenseTypeRepository = None, service: ExpenseTypeService = None, **kwargs):
        super().__init__(**kwargs)
        self.repository = repository or ExpenseTypeRepository()
        self.service = service or build_expense_type_service(
            expense_type_repository=self.repository
        )

    def list(self, request):
        '''
        Obtiene todos los tipos de gasto.
        '''
        expense_types = self.repository.get_all_expense_types()
        expense_types_serialized = ExpenseTypeSerializer(expense_types, many=True)
        return Response(expense_types_serialized.data, status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        '''
        Obtiene un tipo de gasto por ID.
        '''
        try:
            expense_type = self.repository.get_expense_type_by_id(pk)
            if not expense_type:
                raise ExpenseTypeNotFoundException('El tipo de gasto seleccionado no existe')

            expense_type_serialized = ExpenseTypeSerializer(expense_type)
            return Response(expense_type_serialized.data, status=status.HTTP_200_OK)
        except ExpenseTypeNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception:
            logger.exception('Error al obtener tipo de gasto pk=%s', pk)
            return Response({'error': 'Ocurrió un error inesperado'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def create(self, request):
        '''
        Crea un nuevo tipo de gasto.
        '''
        serializer = ExpenseTypeSerializer(data=request.data)

        if serializer.is_valid():
            try:
                expense_type = self.repository.create_expense_type(serializer.validated_data)
                expense_type_serialized = ExpenseTypeSerializer(expense_type)
                return Response(expense_type_serialized.data, status=status.HTTP_201_CREATED)
            except Exception as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, pk=None):
        '''
        Actualiza un tipo de gasto.
        '''
        try:
            expense_type = self.repository.get_expense_type_by_id(pk)
            if not expense_type:
                raise ExpenseTypeNotFoundException('Tipo de gasto no encontrado.')

            self._check_system_protected(expense_type)

            serializer = ExpenseTypeSerializer(expense_type, data=request.data)
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

            expense_type = self.repository.modify_expense_type(expense_type, serializer.validated_data)
            expense_type_serialized = ExpenseTypeSerializer(expense_type)
            return Response(expense_type_serialized.data, status=status.HTTP_200_OK)

        except SystemEntityException as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except ExpenseTypeNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception:
            logger.exception('Error al actualizar tipo de gasto pk=%s', pk)
            return Response({'error': 'Ocurrió un error inesperado'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, pk=None):
        '''
        Elimina un tipo de gasto si no tiene gastos cargados.
        '''
        try:
            expense_type = self.repository.get_expense_type_by_id(pk)
            if not expense_type:
                raise ExpenseTypeNotFoundException('El tipo de gasto seleccionado no existe')

            self._check_system_protected(expense_type)

            self.service.delete_expense_type(expense_type)
            return Response({'message': 'Tipo de gasto eliminado exitosamente'}, status=status.HTTP_204_NO_CONTENT)

        except (SystemEntityException, ExpenseTypeHasExpensesException) as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except ExpenseTypeNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception:
            logger.exception('Error al eliminar tipo de gasto pk=%s', pk)
            return Response({'error': 'Ocurrió un error inesperado'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
