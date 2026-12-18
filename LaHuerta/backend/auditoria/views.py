import logging
from rest_framework import viewsets, status
from rest_framework.response import Response
from autenticacion.permissions import IsSuperuser
from .serializers import AuditListItemSerializer, AuditListQueryParamsSerializer, AuditTrailSerializer
from .exceptions import AuditEntityNotFoundException, AuditRecordNotFoundException
from .factory import build_audit_service

logger = logging.getLogger(__name__)


class AuditViewSet(viewsets.ViewSet):
    '''
    Auditoría de un registro (DEV-156): quién lo cargó, lo modificó y lo anuló, y qué cambió en cada
    modificación. Solo lectura: el historial lo guarda django-simple-history en cada guardado.
    Solo la consulta el superusuario (el socio).
    '''
    permission_classes = [IsSuperuser]

    def __init__(self, service=None, **kwargs):
        super().__init__(**kwargs)
        self.service = service or build_audit_service()

    def list(self, request):
        '''
        Listado general de la auditoría: los cambios de todas las secciones, del más nuevo al más
        viejo. Filtros: fecha_desde, fecha_hasta, usuario (id), seccion (clave de la entidad) y tipo.
        '''
        params_serializer = AuditListQueryParamsSerializer(data=request.query_params)
        params_serializer.is_valid(raise_exception=True)
        params = params_serializer.validated_data

        try:
            changes = self.service.list_changes(
                date_from=params.get('fecha_desde'),
                date_to=params.get('fecha_hasta'),
                user=params.get('usuario'),
                entity=params.get('seccion'),
                change_type=params.get('tipo'),
            )
            return Response(AuditListItemSerializer(changes, many=True).data, status=status.HTTP_200_OK)

        except Exception:
            logger.exception("Error al listar la auditoría")
            return Response(
                {'detail': 'Error al obtener la auditoría.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def retrieve(self, request, entity=None, pk=None):
        try:
            trail = self.service.get_audit_trail(entity, pk)
            return Response(AuditTrailSerializer(trail).data, status=status.HTTP_200_OK)

        except (AuditEntityNotFoundException, AuditRecordNotFoundException) as e:
            return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)

        except Exception:
            logger.exception("Error al obtener la auditoría de %s pk=%s", entity, pk)
            return Response(
                {'detail': 'Error al obtener la auditoría.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
