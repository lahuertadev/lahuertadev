import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .repositories import BuyRepository
from .interfaces import IBuyRepository
from .service import BuyService
from .serializers import (
    BuyResponseSerializer,
    BuyDetailResponseSerializer,
    BuyCreateSerializer,
    BuyBulkCreateSerializer,
    BuyUpdateSerializer,
    BuyCancelSerializer,
    BuyQueryParamsSerializer,
)
from .exceptions import (
    BuyCancelBlockedException,
    BuyEditBlockedException,
    BuyNotFoundException,
    BuySupplierChangeBlockedException,
)
from .factory import build_buy_service
from proveedor.interfaces import ISupplierAccountRepository
from proveedor.repositories import SupplierAccountRepository
from proveedor.serializers import SupplierAccountMovementSerializer

logger = logging.getLogger(__name__)


class BuyViewSet(viewsets.ViewSet):
    '''
    Gestión de compras a proveedores.
    '''

    def __init__(self, repository: IBuyRepository = None, service: BuyService = None,
                 account_repository: ISupplierAccountRepository = None, **kwargs):
        super().__init__(**kwargs)
        self.repository = repository or BuyRepository()
        self.account_repository = account_repository or SupplierAccountRepository()
        self.service = service or build_buy_service(
            buy_repository=self.repository
        )

    def list(self, request):
        '''
        Lista las compras vigentes. Acepta filtros por proveedor_id, proveedor (supplier: puesto o nombre),
        fechas, importe y payment_status (por_pagar: pendientes y parciales; abonadas; anuladas: solo
        las anuladas).
        '''
        serializer = BuyQueryParamsSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        try:
            buys = self.repository.get_all(
                proveedor_id=serializer.validated_data.get('proveedor_id'),
                fecha_desde=serializer.validated_data.get('fecha_desde'),
                fecha_hasta=serializer.validated_data.get('fecha_hasta'),
                importe_min=serializer.validated_data.get('importe_min'),
                importe_max=serializer.validated_data.get('importe_max'),
                supplier=serializer.validated_data.get('supplier'),
                payment_status=serializer.validated_data.get('payment_status'),
            )

            response_serializer = BuyResponseSerializer(buys, many=True)
            return Response(response_serializer.data, status=status.HTTP_200_OK)

        except Exception:
            logger.exception("Error al listar compras")
            return Response({'detail': 'Error al obtener las compras.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def retrieve(self, request, pk=None):
        '''
        Devuelve el detalle de una compra con sus ítems, sus pagos y sus movimientos de cuenta corriente.
        '''
        try:
            buy = self.repository.get_by_id(pk)

            if not buy:
                raise BuyNotFoundException('Compra no encontrada.')

            data = BuyDetailResponseSerializer(buy).data
            data['account_movements'] = SupplierAccountMovementSerializer(
                self.account_repository.get_by_buy(buy), many=True,
            ).data
            return Response(data, status=status.HTTP_200_OK)

        except BuyNotFoundException as e:
            return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)

        except Exception:
            logger.exception("Error al obtener compra pk=%s", pk)
            return Response({'detail': 'Error al obtener la compra.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def create(self, request):
        '''
        Registra una compra con el importe total o con sus ítems, y actualiza la cuenta corriente del proveedor.
        Con ítems el importe se calcula como Σ(cantidad_producto × precio_bulto); la deuda es el importe menos la seña.
        '''
        serializer = BuyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            buy = self.service.create_buy(serializer.validated_data)

            response_serializer = BuyResponseSerializer(buy)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)

        except Exception:
            logger.exception("Error al crear compra")
            return Response({'detail': 'Error al crear la compra.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def bulk_create(self, request):
        '''
        Carga masiva: registra varias compras (una por proveedor) para una misma fecha.
        Cada compra se valida y guarda de forma independiente: las válidas se guardan
        aunque otras fallen. Responde 201 si se guardaron todas, 207 si algunas y 400 si ninguna.
        '''
        serializer = BuyBulkCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            buy_date = serializer.validated_data['fecha']
            valid_buys = []
            errors = []

            for index, buy_data in enumerate(serializer.validated_data['compras']):
                buy_serializer = BuyCreateSerializer(data={**buy_data, 'fecha': buy_date})
                if buy_serializer.is_valid():
                    valid_buys.append((index, buy_serializer.validated_data))
                else:
                    errors.append({'index': index, 'errores': buy_serializer.errors})

            created, failed = self.service.create_bulk_buys(valid_buys)
            for index, error in failed:
                logger.error("Error al crear compra en carga masiva index=%s", index, exc_info=error)
                errors.append({'index': index, 'errores': {'detail': 'Error al guardar la compra.'}})

            response_data = {
                'creadas': [
                    {'index': index, 'compra': BuyResponseSerializer(buy).data}
                    for index, buy in created
                ],
                'errores': sorted(errors, key=lambda error: error['index']),
            }

            if not errors:
                response_status = status.HTTP_201_CREATED
            elif created:
                response_status = status.HTTP_207_MULTI_STATUS
            else:
                response_status = status.HTTP_400_BAD_REQUEST

            return Response(response_data, status=response_status)

        except Exception:
            logger.exception("Error en carga masiva de compras")
            return Response({'detail': 'Error al registrar la carga masiva de compras.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def update(self, request, pk=None):
        '''
        Reemplaza los datos de una compra existente (PUT).
        Si se envían ítems se eliminan los anteriores y se crean los nuevos.
        La cuenta corriente del proveedor se ajusta con la diferencia de importes.
        '''
        serializer = BuyUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            buy = self.service.update_buy(
                buy_id=pk,
                data=serializer.validated_data,
            )

            response_serializer = BuyResponseSerializer(buy)
            return Response(response_serializer.data, status=status.HTTP_200_OK)

        except BuyNotFoundException as e:
            return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)

        except (BuySupplierChangeBlockedException, BuyEditBlockedException) as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        except Exception:
            logger.exception("Error al actualizar compra pk=%s", pk)
            return Response({'detail': 'Error al actualizar la compra.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def partial_update(self, request, pk=None):
        '''
        Actualización parcial de una compra (PATCH).
        Solo se modifican los campos enviados.
        '''
        serializer = BuyUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        try:
            buy = self.service.update_buy(
                buy_id=pk,
                data=serializer.validated_data,
            )

            response_serializer = BuyResponseSerializer(buy)
            return Response(response_serializer.data, status=status.HTTP_200_OK)

        except BuyNotFoundException as e:
            return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)

        except (BuySupplierChangeBlockedException, BuyEditBlockedException) as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        except Exception:
            logger.exception("Error al actualizar compra pk=%s", pk)
            return Response({'detail': 'Error al actualizar la compra.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        '''
        Anula la compra. Una compra no se elimina: queda
        como registro con estado Anulada. Ver BuyService.cancel_buy.
        '''
        serializer = BuyCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            buy = self.service.cancel_buy(buy_id=pk, reason=serializer.validated_data['motivo'])
            return Response(BuyDetailResponseSerializer(buy).data, status=status.HTTP_200_OK)

        except BuyNotFoundException as e:
            return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)

        except BuyCancelBlockedException as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        except Exception:
            logger.exception("Error al anular compra pk=%s", pk)
            return Response({'detail': 'Error al anular la compra.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
