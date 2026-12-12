from django.db.models import F, Q, Sum, DecimalField, Value
from django.db.models.functions import Coalesce
from .models import Compra
from .interfaces import IBuyRepository
from pago_compra.constants import PaymentState
from .constants import BuyState, LIST_STATUS_CANCELLED, LIST_STATUS_PAID, LIST_STATUS_UNPAID


def _annotate_payments(qs):
    '''total_payments: lo que los pagos vigentes le imputan a la compra.'''
    return qs.annotate(
        total_payments=Coalesce(
            Sum(
                'payment_applications__importe',
                filter=Q(payment_applications__pago_compra__estado_pago=PaymentState.VIGENTE),
            ),
            Value(0, output_field=DecimalField()),
        )
    )


class BuyRepository(IBuyRepository):

    def get_all(self, proveedor_id=None, fecha_desde=None, fecha_hasta=None,
                importe_min=None, importe_max=None, supplier=None, payment_status=None):
        qs = _annotate_payments(
            Compra.objects
            .select_related('proveedor')
            .prefetch_related('proveedor__contactos', 'payment_applications__pago_compra')
        )

        if payment_status == LIST_STATUS_CANCELLED:
            qs = qs.filter(estado_compra=BuyState.ANULADA)
        else:
            qs = qs.filter(estado_compra=BuyState.VIGENTE)

        if proveedor_id:
            qs = qs.filter(proveedor_id=proveedor_id)
        if supplier:
            qs = qs.filter(self._supplier_search(supplier))
        if fecha_desde:
            qs = qs.filter(fecha__gte=fecha_desde)
        if fecha_hasta:
            qs = qs.filter(fecha__lte=fecha_hasta)
        if importe_min is not None:
            qs = qs.filter(importe__gte=importe_min)
        if importe_max is not None:
            qs = qs.filter(importe__lte=importe_max)
        # Lo pagado es la seña más lo que le imputan los pagos vigentes, igual que en BuyService.calculate_payment_status.
        if payment_status == LIST_STATUS_UNPAID:
            qs = qs.filter(importe__gt=F('total_payments') + F('senia'))
        elif payment_status == LIST_STATUS_PAID:
            qs = qs.filter(importe__lte=F('total_payments') + F('senia'))

        return qs.order_by('-fecha', '-id')

    @staticmethod
    def _supplier_search(text):
        '''Igual que en Pagos de Compras: un número busca por puesto exacto o por nombre; un texto, solo por nombre.'''
        text = text.strip()
        condition = Q(proveedor__nombre__icontains=text)
        if text.isdigit():
            condition |= Q(proveedor__puesto=int(text))
        return condition

    def get_by_id(self, id):
        return (
            _annotate_payments(Compra.objects.select_related('proveedor'))
            .prefetch_related(
                'payment_applications__pago_compra__tipo_pago',
                'payment_applications__pago_compra__client_check_uses__cheque__estado',
                'payment_applications__pago_compra__own_check_uses__cheque_propio',
            )
            .filter(id=id)
            .first()
        )

    def create(self, proveedor, fecha, importe, senia):
        compra = Compra(
            proveedor=proveedor,
            fecha=fecha,
            importe=importe,
            senia=senia,
        )
        compra.save()
        return compra

    def save(self, buy):
        buy.save()
        return buy

    def update(self, buy, data):
        for field, value in data.items():
            setattr(buy, field, value)
        buy.save(update_fields=list(data.keys()))
        return buy
