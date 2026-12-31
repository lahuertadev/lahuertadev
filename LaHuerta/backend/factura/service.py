from django.conf import settings
from django.db import transaction
from .interfaces import IBillRepository
from cliente.interfaces import IClientRepository
from factura_producto.interfaces import IBillProductRepository
from lista_precios_producto.interfaces import IProductPriceListRepository
from .exceptions import (
    BillNotFoundException,
    BillHasPaymentsException,
    BillAlreadyEmittedException,
    BillTypeChangeNotAllowedException,
    PriceNotFoundError,
    DebitNoteValidationError,
    CreditNoteValidationError,
    DeliveryNoteInvoiceValidationError,
    DeliveryNoteAlreadyInvoicedException,
    )
from arca.service import ARCAService
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
from .constants import (
    INVOICE_CODES,
    NOTE_CODES,
    DEBIT_NOTE_CODES, 
    DEBIT_NOTE_TO_INVOICE_CODE, 
    CREDIT_NOTE_CODES, 
    CREDIT_NOTE_TO_INVOICE_CODE, 
    MANUAL_PRICE_CODES, 
    PRICE_ROUNDING_STEP,
    AFIP_IVA_CODES
    )
from collections import defaultdict


class BillService:

    def __init__(self,
        bill_repository: IBillRepository,
        bill_product_repository: IBillProductRepository,
        client_repository: IClientRepository,
        price_list_product_repository: IProductPriceListRepository,
        arca_service: ARCAService = None,
    ):
        self.bill_repository = bill_repository
        self.bill_product_repository = bill_product_repository
        self.client_repository = client_repository
        self.price_list_product_repository = price_list_product_repository
        self.arca_service = arca_service or ARCAService(homologacion=settings.DEBUG)

    @transaction.atomic
    def create_bill(self, data: dict):
        products = data.pop('items')
        client = data['cliente']
        associated_bill = data.get('factura_asociada')
        bill_type = data['tipo_factura']

        if bill_type.codigo_afip in DEBIT_NOTE_CODES:
            self._validate_debit_note(bill_type, associated_bill)

        if bill_type.codigo_afip in CREDIT_NOTE_CODES:
            self._validate_credit_note(bill_type, associated_bill)

        # Una factura puede salir del remito del día: lo reemplaza en la cuenta corriente.
        invoiced_delivery_note = None
        if bill_type.codigo_afip in INVOICE_CODES and associated_bill:
            self._validate_delivery_note_invoice(client, associated_bill)
            invoiced_delivery_note = associated_bill
        elif bill_type.codigo_afip not in NOTE_CODES and associated_bill:
            raise DeliveryNoteInvoiceValidationError(
                'Solo las facturas y las notas de débito o crédito pueden tener un comprobante asociado.'
            )

        products_with_price = self._get_products_with_price(client, bill_type, products)

        subtotal = self._calculate_total_amount(products_with_price)
        total = self._compute_total(products_with_price, bill_type)

        # El número (y en los electrónicos el CAE) se obtiene antes de guardar, así el comprobante
        # se guarda una sola vez y la Auditoría registra solo su Alta.
        receipt = self._issue_receipt(bill_type, client, associated_bill, data['fecha'], subtotal, total, products_with_price)

        bill = self.bill_repository.create(
            client=client,
            bill_type=bill_type,
            date=data['fecha'],
            subtotal=subtotal,
            total=total,
            associated_bill=associated_bill,
            receipt_number=receipt['numero_comprobante'],
            cae=receipt.get('cae'),
            cae_expiration=receipt.get('cae_vto'),
        )

        self.bill_product_repository.create_products(bill, products_with_price)

        if bill_type.codigo_afip in CREDIT_NOTE_CODES:
            client.cuenta_corriente -= total
        else:
            client.cuenta_corriente += total
        if invoiced_delivery_note:
            client.cuenta_corriente -= invoiced_delivery_note.total
        self.client_repository.update_balance(client)

        return bill

    def _issue_receipt(self, bill_type, client, associated_bill, date, subtotal, total, products_with_price) -> dict:
        '''
        Numera el comprobante antes de guardarlo:
        - Electrónico: lo emite en ARCA y devuelve numero_comprobante, cae y cae_vto. Si ARCA lo
          rechaza, la excepción corta el alta y no se guarda nada.
        - Remito: el siguiente número de su tipo.
        '''
        if bill_type.codigo_afip is None:
            last_number = self.bill_repository.get_last_receipt_number(bill_type.id)
            return {'numero_comprobante': last_number + 1}

        # El remito no existe en ARCA: solo las ND y NC se informan con su factura.
        cbte_asoc = None
        if associated_bill and bill_type.codigo_afip in NOTE_CODES:
            cbte_asoc = {
                'tipo': associated_bill.tipo_factura.codigo_afip,
                'nro': associated_bill.numero_comprobante,
            }
        return self.arca_service.emit_receipt(
            tipo_cbte=bill_type.codigo_afip,
            importe_total=float(total),
            importe_neto=float(subtotal),
            iva_breakdown=self._build_iva_breakdown(products_with_price),
            fecha=date,
            cuit_receptor=client.cuit,
            condicion_iva_receptor_id=client.condicion_IVA.codigo_afip,
            cbte_asoc=cbte_asoc,
        )

    @transaction.atomic
    def update_bill(self, bill_id: int, data: dict):

        bill = self.bill_repository.get_by_id(bill_id)
        if not bill:
            raise BillNotFoundException('Factura no encontrada.')

        if bill.cae:
            raise BillAlreadyEmittedException(
                'La factura ya fue emitida por AFIP y no puede modificarse.'
            )

        if bill.comprobantes_asociados.exists():
            raise DeliveryNoteAlreadyInvoicedException(
                'El remito ya fue facturado y no puede modificarse.'
            )

        old_total_amount = bill.total
        old_client = bill.cliente

        new_client = data.get('cliente', old_client)

        if 'fecha' in data:
            bill.fecha = data['fecha']

        if 'tipo_factura' in data and data['tipo_factura'].id != bill.tipo_factura.id:
            raise BillTypeChangeNotAllowedException(
                'El tipo de comprobante no se puede cambiar al editar.'
            )

        products = data.get('items', None)

        if products is not None:
            products_with_price = self._get_products_with_price(new_client, bill.tipo_factura, products)
            new_total_amount = self._calculate_total_amount(products_with_price)
            bill.subtotal = new_total_amount
            bill.total = new_total_amount
            self.bill_product_repository.replace_products(bill, products_with_price)
        else:
            new_total_amount = old_total_amount

        self._adjust_client_balance(old_client, new_client, old_total_amount, new_total_amount)

        bill.cliente = new_client
        self.bill_repository.save(bill)

        return bill

    @transaction.atomic
    def delete_bill(self, bill_id: int):

        bill = self.bill_repository.get_by_id(bill_id)
        if not bill:
            raise BillNotFoundException('Factura no encontrada.')

        if bill.cae:
            raise BillAlreadyEmittedException(
                'La factura ya fue emitida por AFIP y no puede eliminarse.'
            )

        if bill.comprobantes_asociados.exists():
            raise DeliveryNoteAlreadyInvoicedException(
                'El remito ya fue facturado y no puede eliminarse.'
            )

        if bill.pagofactura_set.exists():
            raise BillHasPaymentsException(
                'La factura tiene pagos asociados. '
                'Eliminá las imputaciones antes de continuar.'
            )

        total_amount = bill.total
        client = bill.cliente

        client.cuenta_corriente -= total_amount
        self.client_repository.update_balance(client)

        self.bill_repository.delete(bill)

    def _validate_debit_note(self, bill_type, associated_bill):
        if not associated_bill:
            raise DebitNoteValidationError(
                'Las Notas de Débito deben referenciar una factura original.'
            )
        if not associated_bill.cae:
            raise DebitNoteValidationError(
                'La factura asociada debe estar emitida por AFIP.'
            )
        expected_invoice_code = DEBIT_NOTE_TO_INVOICE_CODE.get(bill_type.codigo_afip)
        if associated_bill.tipo_factura.codigo_afip != expected_invoice_code:
            letter = bill_type.descripcion.split()[-1]
            raise DebitNoteValidationError(
                f'Tipo incompatible: una {bill_type.descripcion} solo puede asociarse '
                f'a una Factura {letter}.'
            )
        
    def _validate_credit_note(self, bill_type, associated_bill):
        if not associated_bill:
            raise CreditNoteValidationError(
                'Las Notas de Crédito deben referenciar una factura original.'
            )
        if not associated_bill.cae:
            raise CreditNoteValidationError(
                'La factura asociada debe estar emitida por AFIP.'
            )
        expected_invoice_code = CREDIT_NOTE_TO_INVOICE_CODE.get(bill_type.codigo_afip)
        if associated_bill.tipo_factura.codigo_afip != expected_invoice_code:
            letter = bill_type.descripcion.split()[-1]
            raise CreditNoteValidationError(
                f'Tipo incompatible: una {bill_type.descripcion} solo puede asociarse '
                f'a una Factura {letter}.'
            )

    def _validate_delivery_note_invoice(self, client, delivery_note):
        if delivery_note.tipo_factura.codigo_afip is not None:
            raise DeliveryNoteInvoiceValidationError(
                'Una factura solo puede asociarse a un remito.'
            )
        if delivery_note.cliente_id != client.id:
            raise DeliveryNoteInvoiceValidationError(
                'El remito elegido es de otro cliente.'
            )
        if delivery_note.comprobantes_asociados.exists():
            raise DeliveryNoteInvoiceValidationError(
                'El remito elegido ya fue facturado.'
            )

    def _get_products_with_price(self, client, bill_type, products: list[dict]) -> list[dict]:
        '''
        Decide de dónde sale el precio de cada ítem:
        - ND/NC: precio manual.
        - Cliente sin lista de precios: precio manual.
        - Resto: precio de la lista del cliente.
        En facturas y remitos el precio unitario se redondea para arriba a la centena.
        '''
        if bill_type.codigo_afip in MANUAL_PRICE_CODES:
            return self._use_manual_prices(
                products,
                'Para Notas de Débito y Crédito el precio debe ingresarse manualmente.',
            )

        if not client.lista_precios_id:
            products_with_price = self._use_manual_prices(
                products,
                f'El cliente {client.razon_social} no tiene lista de precios: '
                'el precio debe ingresarse manualmente.',
            )
        else:
            products_with_price = self._resolve_prices(client, products)

        return [
            {**product, 'precio_aplicado': self._round_unit_price(product['precio_aplicado'])}
            for product in products_with_price
        ]

    def _round_unit_price(self, price) -> Decimal:
        '''
        Redondea el precio unitario para arriba a la centena: 2.678,88 → 2.700.
        '''
        steps = (Decimal(str(price)) / PRICE_ROUNDING_STEP).to_integral_value(rounding=ROUND_CEILING)
        return steps * PRICE_ROUNDING_STEP

    def _use_manual_prices(self, products: list[dict], reason: str) -> list[dict]:
        for product in products:
            if not product.get('precio_aplicado'):
                raise PriceNotFoundError(
                    f'El producto "{product["producto"]}" no tiene precio ingresado. {reason}'
                )
        return products

    def _resolve_prices(self, client, products: list[dict]) -> list[dict]:
        """
        Para cada ítem, busca el precio en ListaPreciosProducto según la lista
        activa del cliente y el tipo_venta seleccionado. Agrega precio_aplicado.
        """
        if not client.lista_precios_id:
            raise PriceNotFoundError(
                f'El cliente {client.razon_social} no tiene lista de precios asignada.'
            )

        enriched = []
        for product in products:
            entry = self.price_list_product_repository.get_by_product_and_sale_type(
                price_list_id=client.lista_precios_id,
                product_id=product['producto'].id,
                sale_type_id=product['tipo_venta'].id,
            )

            if not entry:
                raise PriceNotFoundError(
                    f'No se encontró precio para el producto "{product["producto"]}" '
                    f'con tipo de venta "{product["tipo_venta"]}" '
                    f'en la lista de precios del cliente.'
                )

            enriched.append({**product, 'precio_aplicado': entry.precio})

        return enriched

    def _calculate_total_amount(self, products: list[dict]) -> Decimal:
        return sum(
            product['cantidad'] * product['precio_aplicado']
            for product in products
        )

    def _compute_total(self, products: list[dict], bill_type) -> Decimal:
        """
        Calcula el importe total del comprobante con IVA incluido.
        Para remitos (sin codigo_afip) devuelve el subtotal sin aplicar IVA.
        Para comprobantes electrónicos aplica la alícuota de cada ítem por separado,
        """
        if bill_type.codigo_afip is None:
            return self._calculate_total_amount(products)
        total = Decimal('0')
        for product in products:
            item_net = product['cantidad'] * product['precio_aplicado']
            rate = Decimal(str(product.get('iva_rate', '10.5')))
            total += item_net * (1 + rate / 100)
        return total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def _build_iva_breakdown(self, products: list[dict]) -> list[dict]:
        """
        Agrupa los ítems por alícuota de IVA y devuelve el detalle que AFIP
        requiere en AgregarIva: código de tasa, base imponible e importe de IVA.
        """
        
        groups = defaultdict(lambda: {'base': Decimal('0'), 'amount': Decimal('0')})
        for product in products:
            item_net = product['cantidad'] * product['precio_aplicado']
            rate = Decimal(str(product.get('iva_rate', '10.5')))
            iva_amount = (item_net * rate / 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            iva_id = AFIP_IVA_CODES.get(rate, 4)
            groups[iva_id]['base'] += item_net
            groups[iva_id]['amount'] += iva_amount
        return [
            {'iva_id': iva_id, 'base_imp': float(v['base']), 'importe': float(v['amount'])}
            for iva_id, v in groups.items()
        ]

    def _adjust_client_balance(self, old_client, new_client, old_amount: Decimal, new_amount: Decimal) -> None:
        '''
        Ajusta la cuenta corriente del cliente.
        '''
        client_changed = old_client != new_client
        amount_changed = old_amount != new_amount

        if client_changed:
            old_client.cuenta_corriente -= old_amount
            self.client_repository.update_balance(old_client)

            new_client.cuenta_corriente += new_amount
            self.client_repository.update_balance(new_client)

            return

        if amount_changed:
            difference = new_amount - old_amount
            old_client.cuenta_corriente += difference
            self.client_repository.update_balance(old_client)
