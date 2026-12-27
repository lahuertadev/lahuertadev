from django.db import transaction
from django.db.models import Exists, Max, OuterRef
from .constants import INVOICE_CODES
from .models import Factura
from .interfaces import IBillRepository

def _with_invoiced_flag(queryset):
    '''
    Agrega `facturado`: el remito ya tiene una factura hecha a partir de él.
    '''
    invoices = Factura.objects.filter(
        factura_asociada=OuterRef('pk'),
        tipo_factura__codigo_afip__in=INVOICE_CODES,
    )
    return queryset.annotate(facturado=Exists(invoices))


class BillRepository(IBillRepository):

    def get_all(self, client_id=None, cuit=None, business_name=None,
                amount_min=None, amount_max=None, date_from=None, date_to=None,
                bill_type_id=None):
        qs = _with_invoiced_flag(
            Factura.objects.select_related('cliente', 'tipo_factura').prefetch_related('cliente__contactos')
        )
        if client_id:
            qs = qs.filter(cliente_id=client_id)
        if cuit:
            qs = qs.filter(cliente__cuit__icontains=cuit)
        if business_name:
            qs = qs.filter(cliente__razon_social__icontains=business_name)
        if amount_min is not None:
            qs = qs.filter(total__gte=amount_min)
        if amount_max is not None:
            qs = qs.filter(total__lte=amount_max)
        if date_from:
            qs = qs.filter(fecha__gte=date_from)
        if date_to:
            qs = qs.filter(fecha__lte=date_to)
        if bill_type_id:
            qs = qs.filter(tipo_factura_id=bill_type_id)
        return qs.order_by('-fecha', '-id')

    def get_by_id(self, id):
        return (
            _with_invoiced_flag(Factura.objects.select_related('cliente', 'tipo_factura'))
            .filter(id=id)
            .first()
        )

    def create(self, client, bill_type, date, subtotal, total, associated_bill=None,
               receipt_number=None, cae=None, cae_expiration=None):
        factura = Factura(
            cliente=client,
            tipo_factura=bill_type,
            fecha=date,
            subtotal=subtotal,
            total=total,
            factura_asociada=associated_bill,
            numero_comprobante=receipt_number,
            cae=cae,
            cae_vto=cae_expiration,
        )
        factura.save()
        return factura

    def save(self, bill):
        bill.save()
        return bill
    
    def delete(self, bill):
        bill.delete()

    def get_last_receipt_number(self, bill_type_id: int) -> int:
        result = Factura.objects.filter(tipo_factura_id=bill_type_id).aggregate(Max('numero_comprobante'))
        return result['numero_comprobante__max'] or 0