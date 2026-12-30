import pytest
from datetime import date
from decimal import Decimal
from unittest.mock import Mock, patch

from django.test import override_settings

from factura.service import BillService
from factura.exceptions import (
    BillNotFoundException, BillHasPaymentsException,
    BillAlreadyEmittedException, PriceNotFoundError, DebitNoteValidationError,
    CreditNoteValidationError, DeliveryNoteInvoiceValidationError,
    DeliveryNoteAlreadyInvoicedException, BillTypeChangeNotAllowedException,
)
from arca.exceptions import WSAAAuthenticationError, WSFEEmissionError
from core.tests.mocks import mock_bill, mock_bill_type, mock_client, mock_product, mock_product_price, mock_sale_type


# ── Helpers ────────────────────────────────────────────────────────────────────

def _make_service(arca_result=None, arca_raises=None):
    bill_repo = Mock()
    bill_product_repo = Mock()
    client_repo = Mock()
    price_repo = Mock()
    arca_service = Mock()

    if arca_raises:
        arca_service.emit_receipt.side_effect = arca_raises
    else:
        arca_service.emit_receipt.return_value = arca_result or {
            'numero_comprobante': 1,
            'cae': '12345678901234',
            'cae_vto': date(2026, 6, 1),
        }

    service = BillService(
        bill_repository=bill_repo,
        bill_product_repository=bill_product_repo,
        client_repository=client_repo,
        price_list_product_repository=price_repo,
        arca_service=arca_service,
    )
    return service, bill_repo, bill_product_repo, client_repo, price_repo, arca_service


def _make_items(qty=Decimal("10"), price=Decimal("1000"), iva_rate='10.5'):
    entry = mock_product_price(precio=price)
    items = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': qty, 'iva_rate': iva_rate}]
    return items, entry


def _make_associated_bill(cae='12345678901234', invoice_type_code=1):
    bill_type = mock_bill_type(codigo_afip=invoice_type_code, descripcion="Factura A")
    return mock_bill(cae=cae, numero_comprobante=1, tipo_factura=bill_type)


def _make_bill_mock():
    bill = mock_bill(total=Decimal("0"))
    bill.pagofactura_set.exists.return_value = False
    return bill


# ── ARCAService por defecto (homologacion segun entorno) ────────────────────────

@override_settings(DEBUG=False)
@patch('factura.service.ARCAService')
def test_default_arca_service_usa_homologacion_false_en_produccion(mock_arca_cls):
    BillService(
        bill_repository=Mock(),
        bill_product_repository=Mock(),
        client_repository=Mock(),
        price_list_product_repository=Mock(),
    )
    mock_arca_cls.assert_called_once_with(homologacion=False)


@override_settings(DEBUG=True)
@patch('factura.service.ARCAService')
def test_default_arca_service_usa_homologacion_true_en_desarrollo(mock_arca_cls):
    BillService(
        bill_repository=Mock(),
        bill_product_repository=Mock(),
        client_repository=Mock(),
        price_list_product_repository=Mock(),
    )
    mock_arca_cls.assert_called_once_with(homologacion=True)


# ── _calculate_total_amount ────────────────────────────────────────────────────

def test_calculate_total_amount_multiple_items():
    service, *_ = _make_service()
    products = [
        {'cantidad': Decimal('10'), 'precio_aplicado': Decimal('100')},
        {'cantidad': Decimal('5'),  'precio_aplicado': Decimal('200')},
    ]
    assert service._calculate_total_amount(products) == Decimal('2000')


def test_calculate_total_amount_single_item():
    service, *_ = _make_service()
    products = [{'cantidad': Decimal('3'), 'precio_aplicado': Decimal('18000')}]
    assert service._calculate_total_amount(products) == Decimal('54000')


# ── _compute_total ─────────────────────────────────────────────────────────────

def test_compute_total_remito_sin_iva():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=None)
    products = [{'cantidad': Decimal('10'), 'precio_aplicado': Decimal('1000'), 'iva_rate': '10.5'}]
    assert service._compute_total(products, bill_type) == Decimal('10000')


def test_compute_total_factura_aplica_iva():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=1)
    products = [{'cantidad': Decimal('10'), 'precio_aplicado': Decimal('1000'), 'iva_rate': '10.5'}]
    assert service._compute_total(products, bill_type) == Decimal('11050.00')


def test_compute_total_multiples_tasas():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=1)
    products = [
        {'cantidad': Decimal('10'), 'precio_aplicado': Decimal('1000'), 'iva_rate': '10.5'},
        {'cantidad': Decimal('5'),  'precio_aplicado': Decimal('1000'), 'iva_rate': '21'},
    ]
    # 10000 * 1.105 + 5000 * 1.21 = 11050 + 6050 = 17100
    assert service._compute_total(products, bill_type) == Decimal('17100.00')


def test_compute_total_usa_default_iva_si_no_viene():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=1)
    products = [{'cantidad': Decimal('10'), 'precio_aplicado': Decimal('1000')}]
    assert service._compute_total(products, bill_type) == Decimal('11050.00')


# ── _build_iva_breakdown ───────────────────────────────────────────────────────

def test_build_iva_breakdown_tasa_unica():
    service, *_ = _make_service()
    products = [
        {'cantidad': Decimal('10'), 'precio_aplicado': Decimal('1000'), 'iva_rate': '10.5'},
        {'cantidad': Decimal('5'),  'precio_aplicado': Decimal('1000'), 'iva_rate': '10.5'},
    ]
    breakdown = service._build_iva_breakdown(products)
    assert len(breakdown) == 1
    assert breakdown[0]['iva_id'] == 4       # código AFIP para 10.5%
    assert breakdown[0]['base_imp'] == 15000
    assert breakdown[0]['importe'] == 1575.0


def test_build_iva_breakdown_multiples_tasas():
    service, *_ = _make_service()
    products = [
        {'cantidad': Decimal('10'), 'precio_aplicado': Decimal('1000'), 'iva_rate': '10.5'},
        {'cantidad': Decimal('5'),  'precio_aplicado': Decimal('1000'), 'iva_rate': '21'},
    ]
    breakdown = service._build_iva_breakdown(products)
    assert len(breakdown) == 2
    ids = {item['iva_id'] for item in breakdown}
    assert 4 in ids   # 10.5%
    assert 5 in ids   # 21%


# ── _resolve_prices ────────────────────────────────────────────────────────────

def test_resolve_prices_ok():
    service, _, __, ___, price_repo, ____ = _make_service()
    client = mock_client()
    entry = mock_product_price(precio=Decimal('18000'))
    price_repo.get_by_product_and_sale_type.return_value = entry

    result = service._resolve_prices(client, [
        {'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('5')}
    ])
    assert result[0]['precio_aplicado'] == Decimal('18000')


def test_resolve_prices_sin_lista_raises():
    service, *_ = _make_service()
    client = mock_client(lista_precios=None)

    with pytest.raises(PriceNotFoundError):
        service._resolve_prices(client, [
            {'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': 1}
        ])


def test_resolve_prices_sin_entrada_raises():
    service, _, __, ___, price_repo, ____ = _make_service()
    client = mock_client()
    price_repo.get_by_product_and_sale_type.return_value = None

    with pytest.raises(PriceNotFoundError):
        service._resolve_prices(client, [
            {'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': 1}
        ])


# ── _use_manual_prices ─────────────────────────────────────────────────────────

def test_use_manual_prices_sin_precio_raises():
    service, *_ = _make_service()
    products = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('5')}]
    with pytest.raises(PriceNotFoundError, match='Motivo de prueba'):
        service._use_manual_prices(products, 'Motivo de prueba.')


def test_use_manual_prices_con_precio_ok():
    service, *_ = _make_service()
    products = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('5'), 'precio_aplicado': Decimal('100')}]
    result = service._use_manual_prices(products, 'Motivo de prueba.')
    assert result == products


# ── _get_products_with_price ───────────────────────────────────────────────────

def test_get_products_with_price_cliente_con_lista_usa_lista():
    service, _, __, ___, price_repo, ____ = _make_service()
    client = mock_client()
    entry = mock_product_price(precio=Decimal('500'))
    price_repo.get_by_product_and_sale_type.return_value = entry
    products = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('2'), 'precio_aplicado': Decimal('999')}]

    result = service._get_products_with_price(client, mock_bill_type(codigo_afip=None), products)

    assert result[0]['precio_aplicado'] == Decimal('500')
    price_repo.get_by_product_and_sale_type.assert_called_once()



# ── Redondeo del precio unitario ───────────────────────────────────────────────

@pytest.mark.parametrize('price, expected', [
    (Decimal('2678.88'), Decimal('2700')),
    (Decimal('4601'), Decimal('4700')),
    (Decimal('744'), Decimal('800')),
    (Decimal('2700'), Decimal('2700')),
    (Decimal('2700.01'), Decimal('2800')),
])
def test_round_unit_price_redondea_para_arriba_a_la_centena(price, expected):
    service, *_ = _make_service()

    assert service._round_unit_price(price) == expected


def test_get_products_with_price_remito_redondea_el_precio_de_la_lista():
    service, _, __, ___, price_repo, ____ = _make_service()
    price_repo.get_by_product_and_sale_type.return_value = mock_product_price(precio=Decimal('744'))
    products = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('2')}]

    result = service._get_products_with_price(mock_client(), mock_bill_type(codigo_afip=None), products)

    assert result[0]['precio_aplicado'] == Decimal('800')


def test_get_products_with_price_factura_redondea_el_precio_manual():
    service, *_ = _make_service()
    client = mock_client(lista_precios=None)
    products = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('1'), 'precio_aplicado': Decimal('2678.88')}]

    result = service._get_products_with_price(client, mock_bill_type(codigo_afip=1), products)

    assert result[0]['precio_aplicado'] == Decimal('2700')


@pytest.mark.parametrize('note_code', [3, 2])
def test_get_products_with_price_notas_no_redondean(note_code):
    service, *_ = _make_service()
    products = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('1'), 'precio_aplicado': Decimal('2678.88')}]

    result = service._get_products_with_price(mock_client(), mock_bill_type(codigo_afip=note_code), products)

    assert result[0]['precio_aplicado'] == Decimal('2678.88')


def test_create_bill_remito_calcula_el_total_con_el_precio_redondeado():
    service, bill_repo, bill_product_repo, _, price_repo, __ = _make_service()
    client = mock_client(cuenta_corriente=Decimal('0'))
    price_repo.get_by_product_and_sale_type.return_value = mock_product_price(precio=Decimal('744'))
    items = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('3')}]
    bill_repo.create.return_value = _make_bill_mock()
    bill_repo.get_last_receipt_number.return_value = 0

    service.create_bill({'cliente': client, 'tipo_factura': mock_bill_type(codigo_afip=None), 'fecha': date.today(), 'items': items})

    _, kwargs = bill_repo.create.call_args
    assert kwargs['total'] == Decimal('2400')
    assert bill_product_repo.create_products.call_args[0][1][0]['precio_aplicado'] == Decimal('800')
    assert client.cuenta_corriente == Decimal('2400')

def test_get_products_with_price_cliente_sin_lista_usa_precio_manual():
    service, _, __, ___, price_repo, ____ = _make_service()
    client = mock_client(lista_precios=None)
    products = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('2'), 'precio_aplicado': Decimal('700')}]

    result = service._get_products_with_price(client, mock_bill_type(codigo_afip=None), products)

    assert result[0]['precio_aplicado'] == Decimal('700')
    price_repo.get_by_product_and_sale_type.assert_not_called()


def test_get_products_with_price_cliente_sin_lista_sin_precio_raises():
    service, *_ = _make_service()
    client = mock_client(lista_precios=None)
    products = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('2')}]

    with pytest.raises(PriceNotFoundError, match='no tiene lista de precios'):
        service._get_products_with_price(client, mock_bill_type(codigo_afip=None), products)


def test_get_products_with_price_nota_credito_usa_precio_manual_aunque_tenga_lista():
    service, _, __, ___, price_repo, ____ = _make_service()
    client = mock_client()
    products = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('2'), 'precio_aplicado': Decimal('300')}]

    result = service._get_products_with_price(client, mock_bill_type(codigo_afip=3), products)

    assert result[0]['precio_aplicado'] == Decimal('300')
    price_repo.get_by_product_and_sale_type.assert_not_called()


def test_get_products_with_price_nota_debito_sin_precio_raises():
    service, *_ = _make_service()
    client = mock_client()
    products = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('2')}]

    with pytest.raises(PriceNotFoundError, match='Notas de Débito y Crédito'):
        service._get_products_with_price(client, mock_bill_type(codigo_afip=2), products)


# ── _validate_debit_note ───────────────────────────────────────────────────────

def test_validate_debit_note_sin_factura_asociada_raises():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=2)
    with pytest.raises(DebitNoteValidationError, match="referenciar"):
        service._validate_debit_note(bill_type, None)


def test_validate_debit_note_factura_sin_cae_raises():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=2)
    associated = _make_associated_bill(cae=None)
    with pytest.raises(DebitNoteValidationError, match="emitida"):
        service._validate_debit_note(bill_type, associated)


def test_validate_debit_note_tipo_incompatible_raises():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=2, descripcion="Nota de Débito A")   # ND A esperaba Factura A (1)
    associated = _make_associated_bill(invoice_type_code=6)                       # pero viene Factura B (6)
    with pytest.raises(DebitNoteValidationError, match="incompatible"):
        service._validate_debit_note(bill_type, associated)


def test_validate_debit_note_ok():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=2)
    associated = _make_associated_bill(invoice_type_code=1)  # ND A → Factura A ✓
    service._validate_debit_note(bill_type, associated)      # no debe lanzar


# ── _adjust_client_balance ─────────────────────────────────────────────────────

def test_adjust_balance_mismo_cliente_importe_aumenta():
    service, _, __, client_repo, ___, ____ = _make_service()
    client = mock_client(cuenta_corriente=Decimal("1000"))
    service._adjust_client_balance(client, client, Decimal("500"), Decimal("700"))
    assert client.cuenta_corriente == Decimal("1200")
    client_repo.update_balance.assert_called_once()


def test_adjust_balance_mismo_cliente_importe_disminuye():
    service, _, __, client_repo, ___, ____ = _make_service()
    client = mock_client(cuenta_corriente=Decimal("1000"))
    service._adjust_client_balance(client, client, Decimal("700"), Decimal("500"))
    assert client.cuenta_corriente == Decimal("800")


def test_adjust_balance_mismo_cliente_mismo_importe_no_actualiza():
    service, _, __, client_repo, ___, ____ = _make_service()
    client = mock_client(cuenta_corriente=Decimal("1000"))
    service._adjust_client_balance(client, client, Decimal("500"), Decimal("500"))
    assert client.cuenta_corriente == Decimal("1000")
    client_repo.update_balance.assert_not_called()


def test_adjust_balance_cliente_cambia():
    service, _, __, client_repo, ___, ____ = _make_service()
    old_client = mock_client(cuenta_corriente=Decimal("2000"))
    new_client = mock_client(cuenta_corriente=Decimal("500"))
    service._adjust_client_balance(old_client, new_client, Decimal("800"), Decimal("1000"))
    assert old_client.cuenta_corriente == Decimal("1200")
    assert new_client.cuenta_corriente == Decimal("1500")
    assert client_repo.update_balance.call_count == 2


# ── create_bill ────────────────────────────────────────────────────────────────

def test_create_bill_remito_numero_secuencial():
    service, bill_repo, _, __, price_repo, arca = _make_service()
    client = mock_client()
    bill_type = mock_bill_type(codigo_afip=None)
    items, entry = _make_items()
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_mock = _make_bill_mock()
    bill_repo.create.return_value = bill_mock
    bill_repo.get_last_receipt_number.return_value = 4

    service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})

    arca.emit_receipt.assert_not_called()
    _, kwargs = bill_repo.create.call_args
    assert kwargs['receipt_number'] == 5
    assert kwargs['cae'] is None


def test_create_bill_remito_total_igual_a_subtotal():
    service, bill_repo, _, client_repo, price_repo, __ = _make_service()
    client = mock_client(cuenta_corriente=Decimal("0"))
    bill_type = mock_bill_type(codigo_afip=None)
    items, entry = _make_items(qty=Decimal("10"), price=Decimal("1000"))
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_mock = _make_bill_mock()
    bill_repo.create.return_value = bill_mock
    bill_repo.get_last_receipt_number.return_value = 0

    service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})

    _, kwargs = bill_repo.create.call_args
    assert kwargs['subtotal'] == Decimal('10000')
    assert kwargs['total'] == Decimal('10000')


def test_create_bill_electronica_total_incluye_iva():
    service, bill_repo, _, client_repo, price_repo, arca = _make_service()
    client = mock_client()
    bill_type = mock_bill_type(codigo_afip=1)
    items, entry = _make_items(qty=Decimal("10"), price=Decimal("1000"), iva_rate='10.5')
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_mock = _make_bill_mock()
    bill_repo.create.return_value = bill_mock

    service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})

    _, kwargs = bill_repo.create.call_args
    assert kwargs['subtotal'] == Decimal('10000')
    assert kwargs['total'] == Decimal('11050.00')


def test_create_bill_cuenta_corriente_usa_total_con_iva():
    service, bill_repo, _, client_repo, price_repo, __ = _make_service()
    client = mock_client(cuenta_corriente=Decimal("0"))
    bill_type = mock_bill_type(codigo_afip=1)
    items, entry = _make_items(qty=Decimal("10"), price=Decimal("1000"), iva_rate='10.5')
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_mock = _make_bill_mock()
    bill_repo.create.return_value = bill_mock

    service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})

    assert client.cuenta_corriente == Decimal('11050.00')


def test_create_bill_electronica_guarda_cae():
    arca_result = {'numero_comprobante': 42, 'cae': '99887766554433', 'cae_vto': date(2026, 6, 30)}
    service, bill_repo, _, __, price_repo, arca = _make_service(arca_result=arca_result)
    client = mock_client()
    bill_type = mock_bill_type(codigo_afip=1)
    items, entry = _make_items()
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_mock = _make_bill_mock()
    bill_repo.create.return_value = bill_mock

    service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})

    arca.emit_receipt.assert_called_once()
    _, kwargs = bill_repo.create.call_args
    assert kwargs['receipt_number'] == 42
    assert kwargs['cae'] == '99887766554433'
    assert kwargs['cae_expiration'] == date(2026, 6, 30)


def test_create_bill_nd_sin_factura_asociada_raises():
    service, bill_repo, _, __, price_repo, ___ = _make_service()
    client = mock_client()
    bill_type = mock_bill_type(codigo_afip=2, descripcion="Nota de Débito A")
    items, entry = _make_items()
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_repo.create.return_value = _make_bill_mock()

    with pytest.raises(DebitNoteValidationError):
        service.create_bill({
            'cliente': client, 'tipo_factura': bill_type,
            'fecha': date.today(), 'items': items,
        })


def test_create_bill_nd_pasa_cbte_asoc_a_arca():
    arca_result = {'numero_comprobante': 1, 'cae': '11111111111111', 'cae_vto': date(2026, 6, 30)}
    service, bill_repo, _, __, price_repo, arca = _make_service(arca_result=arca_result)
    client = mock_client()
    bill_type = mock_bill_type(codigo_afip=2, descripcion="Nota de Débito A")
    associated = _make_associated_bill(cae='99999999999999', invoice_type_code=1)
    items = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('5'), 'precio_aplicado': Decimal('100'), 'iva_rate': '10.5'}]
    bill_repo.create.return_value = _make_bill_mock()

    service.create_bill({
        'cliente': client, 'tipo_factura': bill_type,
        'fecha': date.today(), 'items': items,
        'factura_asociada': associated,
    })

    call_kwargs = arca.emit_receipt.call_args[1]
    assert call_kwargs['cbte_asoc']['tipo'] == 1
    assert call_kwargs['cbte_asoc']['nro'] == 1


def test_create_bill_arca_auth_error_propagates():
    service, bill_repo, _, __, price_repo, ___ = _make_service(arca_raises=WSAAAuthenticationError("auth"))
    client = mock_client()
    bill_type = mock_bill_type(codigo_afip=1)
    items, entry = _make_items()
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_repo.create.return_value = _make_bill_mock()

    with pytest.raises(WSAAAuthenticationError):
        service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})


def test_create_bill_wsfe_error_propagates():
    service, bill_repo, _, __, price_repo, ___ = _make_service(arca_raises=WSFEEmissionError("wsfe"))
    client = mock_client()
    bill_type = mock_bill_type(codigo_afip=1)
    items, entry = _make_items()
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_repo.create.return_value = _make_bill_mock()

    with pytest.raises(WSFEEmissionError):
        service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})


def test_create_bill_cliente_sin_lista_usa_precio_manual():
    service, bill_repo, bill_product_repo, client_repo, price_repo, arca = _make_service()
    client = mock_client(lista_precios=None, cuenta_corriente=Decimal("0"))
    bill_type = mock_bill_type(codigo_afip=None)
    items = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('4'), 'precio_aplicado': Decimal('300')}]
    bill_repo.create.return_value = _make_bill_mock()
    bill_repo.get_last_receipt_number.return_value = 0

    service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})

    price_repo.get_by_product_and_sale_type.assert_not_called()
    _, kwargs = bill_repo.create.call_args
    assert kwargs['subtotal'] == Decimal('1200')
    assert kwargs['total'] == Decimal('1200')
    saved_products = bill_product_repo.create_products.call_args[0][1]
    assert saved_products[0]['precio_aplicado'] == Decimal('300')
    assert client.cuenta_corriente == Decimal('1200')


def test_create_bill_cliente_sin_lista_electronica_aplica_iva_sobre_precio_manual():
    service, bill_repo, _, __, price_repo, arca = _make_service()
    client = mock_client(lista_precios=None)
    bill_type = mock_bill_type(codigo_afip=1)
    items = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('10'), 'precio_aplicado': Decimal('1000'), 'iva_rate': '10.5'}]
    bill_repo.create.return_value = _make_bill_mock()

    service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})

    _, kwargs = bill_repo.create.call_args
    assert kwargs['subtotal'] == Decimal('10000')
    assert kwargs['total'] == Decimal('11050.00')
    arca.emit_receipt.assert_called_once()


def test_create_bill_cliente_sin_lista_sin_precio_raises():
    service, bill_repo, bill_product_repo, client_repo, price_repo, arca = _make_service()
    client = mock_client(lista_precios=None)
    bill_type = mock_bill_type(codigo_afip=None)
    items = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('4')}]

    with pytest.raises(PriceNotFoundError):
        service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})

    bill_repo.create.assert_not_called()
    client_repo.update_balance.assert_not_called()


def test_create_bill_cliente_con_lista_ignora_precio_enviado():
    service, bill_repo, bill_product_repo, _, price_repo, __ = _make_service()
    client = mock_client()
    bill_type = mock_bill_type(codigo_afip=None)
    entry = mock_product_price(precio=Decimal('1000'))
    price_repo.get_by_product_and_sale_type.return_value = entry
    items = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('2'), 'precio_aplicado': Decimal('1')}]
    bill_repo.create.return_value = _make_bill_mock()
    bill_repo.get_last_receipt_number.return_value = 0

    service.create_bill({'cliente': client, 'tipo_factura': bill_type, 'fecha': date.today(), 'items': items})

    saved_products = bill_product_repo.create_products.call_args[0][1]
    assert saved_products[0]['precio_aplicado'] == Decimal('1000')


# ── update_bill ────────────────────────────────────────────────────────────────

def test_update_bill_not_found():
    service, bill_repo, *_ = _make_service()
    bill_repo.get_by_id.return_value = None
    with pytest.raises(BillNotFoundException):
        service.update_bill(999, {})


def test_update_bill_ya_emitida_raises():
    service, bill_repo, *_ = _make_service()
    bill = mock_bill(cae='12345678901234')
    bill_repo.get_by_id.return_value = bill
    with pytest.raises(BillAlreadyEmittedException):
        service.update_bill(1, {'fecha': date.today()})


def test_update_bill_fecha():
    service, bill_repo, _, __, ___, ____ = _make_service()
    client = mock_client()
    bill = mock_bill(total=Decimal("1000"), cae=None, cliente=client)
    bill_repo.get_by_id.return_value = bill

    service.update_bill(1, {'fecha': date(2026, 7, 1)})

    assert bill.fecha == date(2026, 7, 1)
    bill_repo.save.assert_called_once()


def test_update_bill_cambio_de_tipo_raises():
    service, bill_repo, bill_product_repo, client_repo, *_ = _make_service()
    delivery_note_type = mock_bill_type(codigo_afip=None, descripcion="Remito")
    bill = mock_bill(cae=None, cliente=mock_client(), tipo_factura=delivery_note_type)
    bill_repo.get_by_id.return_value = bill

    with pytest.raises(BillTypeChangeNotAllowedException):
        service.update_bill(1, {'tipo_factura': mock_bill_type(codigo_afip=1, descripcion="Factura A")})

    assert bill.tipo_factura is delivery_note_type
    bill_repo.save.assert_not_called()
    bill_product_repo.replace_products.assert_not_called()
    client_repo.update_balance.assert_not_called()


def test_update_bill_mismo_tipo_se_guarda():
    service, bill_repo, *_ = _make_service()
    delivery_note_type = mock_bill_type(codigo_afip=None, descripcion="Remito")
    bill = mock_bill(cae=None, cliente=mock_client(), tipo_factura=delivery_note_type)
    bill_repo.get_by_id.return_value = bill

    service.update_bill(1, {'tipo_factura': delivery_note_type, 'fecha': date(2026, 7, 1)})

    assert bill.tipo_factura is delivery_note_type
    assert bill.fecha == date(2026, 7, 1)
    bill_repo.save.assert_called_once()


def test_update_bill_con_items_recalcula_subtotal_y_total():
    service, bill_repo, bill_product_repo, _, price_repo, __ = _make_service()
    client = mock_client()
    # remito: total == subtotal
    bill = mock_bill(total=Decimal("1000"), cae=None, cliente=client, tipo_factura=mock_bill_type(codigo_afip=None))
    bill_repo.get_by_id.return_value = bill
    entry = mock_product_price(precio=Decimal("2000"))
    price_repo.get_by_product_and_sale_type.return_value = entry

    service.update_bill(1, {
        'items': [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('5')}]
    })

    assert bill.subtotal == Decimal("10000")
    assert bill.total == Decimal("10000")
    bill_product_repo.replace_products.assert_called_once()


def test_update_bill_cliente_sin_lista_usa_precio_manual():
    service, bill_repo, bill_product_repo, client_repo, price_repo, __ = _make_service()
    client = mock_client(lista_precios=None, cuenta_corriente=Decimal("1000"))
    bill = mock_bill(total=Decimal("1000"), cae=None, cliente=client, tipo_factura=mock_bill_type(codigo_afip=None))
    bill_repo.get_by_id.return_value = bill

    service.update_bill(1, {
        'items': [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('3'), 'precio_aplicado': Decimal('500')}]
    })

    price_repo.get_by_product_and_sale_type.assert_not_called()
    assert bill.subtotal == Decimal("1500")
    assert bill.total == Decimal("1500")
    assert client.cuenta_corriente == Decimal("1500")
    bill_product_repo.replace_products.assert_called_once()


def test_update_bill_cliente_sin_lista_sin_precio_raises():
    service, bill_repo, bill_product_repo, *_ = _make_service()
    client = mock_client(lista_precios=None)
    bill = mock_bill(total=Decimal("1000"), cae=None, cliente=client, tipo_factura=mock_bill_type(codigo_afip=None))
    bill_repo.get_by_id.return_value = bill

    with pytest.raises(PriceNotFoundError):
        service.update_bill(1, {
            'items': [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('3')}]
        })

    bill_product_repo.replace_products.assert_not_called()


def test_update_bill_cambio_a_cliente_sin_lista_usa_precio_manual():
    service, bill_repo, _, __, price_repo, ___ = _make_service()
    old_client = mock_client(cuenta_corriente=Decimal("1000"))
    new_client = mock_client(lista_precios=None, cuenta_corriente=Decimal("0"))
    bill = mock_bill(total=Decimal("1000"), cae=None, cliente=old_client, tipo_factura=mock_bill_type(codigo_afip=None))
    bill_repo.get_by_id.return_value = bill

    service.update_bill(1, {
        'cliente': new_client,
        'items': [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('2'), 'precio_aplicado': Decimal('400')}]
    })

    price_repo.get_by_product_and_sale_type.assert_not_called()
    assert bill.total == Decimal("800")
    assert old_client.cuenta_corriente == Decimal("0")
    assert new_client.cuenta_corriente == Decimal("800")


# ── delete_bill ────────────────────────────────────────────────────────────────

def test_delete_bill_not_found():
    service, bill_repo, *_ = _make_service()
    bill_repo.get_by_id.return_value = None
    with pytest.raises(BillNotFoundException):
        service.delete_bill(999)


def test_delete_bill_ya_emitida_raises():
    service, bill_repo, *_ = _make_service()
    bill = mock_bill(cae='12345678901234')
    bill_repo.get_by_id.return_value = bill
    with pytest.raises(BillAlreadyEmittedException):
        service.delete_bill(1)


def test_delete_bill_con_pagos_raises():
    service, bill_repo, *_ = _make_service()
    bill = mock_bill(cae=None)
    bill.pagofactura_set.exists.return_value = True
    bill_repo.get_by_id.return_value = bill
    with pytest.raises(BillHasPaymentsException):
        service.delete_bill(1)


def test_delete_bill_reduce_cuenta_corriente():
    service, bill_repo, _, client_repo, __, ___ = _make_service()
    client = mock_client(cuenta_corriente=Decimal("3000"))
    bill = mock_bill(total=Decimal("1000"), cae=None, cliente=client)
    bill.pagofactura_set.exists.return_value = False
    bill_repo.get_by_id.return_value = bill

    service.delete_bill(1)

    assert client.cuenta_corriente == Decimal("2000")
    client_repo.update_balance.assert_called_once()
    bill_repo.delete.assert_called_once_with(bill)


# ── _validate_credit_note ──────────────────────────────────────────────────────

def test_validate_credit_note_sin_factura_asociada_raises():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=3)
    with pytest.raises(CreditNoteValidationError, match="referenciar"):
        service._validate_credit_note(bill_type, None)


def test_validate_credit_note_factura_sin_cae_raises():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=3)
    associated = _make_associated_bill(cae=None)
    with pytest.raises(CreditNoteValidationError, match="emitida"):
        service._validate_credit_note(bill_type, associated)


def test_validate_credit_note_tipo_incompatible_raises():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=3, descripcion="Nota de Crédito A")  # NC A esperaba Factura A (1)
    associated = _make_associated_bill(invoice_type_code=6)                       # pero viene Factura B (6)
    with pytest.raises(CreditNoteValidationError, match="incompatible"):
        service._validate_credit_note(bill_type, associated)


def test_validate_credit_note_ok():
    service, *_ = _make_service()
    bill_type = mock_bill_type(codigo_afip=3)
    associated = _make_associated_bill(invoice_type_code=1)  # NC A → Factura A ✓
    service._validate_credit_note(bill_type, associated)     # no debe lanzar


# ── create_bill (Notas de Crédito) ─────────────────────────────────────────────

def test_create_bill_nc_sin_factura_asociada_raises():
    service, bill_repo, _, __, price_repo, ___ = _make_service()
    client = mock_client()
    bill_type = mock_bill_type(codigo_afip=3, descripcion="Nota de Crédito A")
    items = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('5'), 'precio_aplicado': Decimal('100'), 'iva_rate': '10.5'}]
    bill_repo.create.return_value = _make_bill_mock()

    with pytest.raises(CreditNoteValidationError):
        service.create_bill({
            'cliente': client, 'tipo_factura': bill_type,
            'fecha': date.today(), 'items': items,
        })


def test_create_bill_nc_resta_cuenta_corriente():
    service, bill_repo, _, client_repo, __, ___ = _make_service()
    client = mock_client(cuenta_corriente=Decimal("5000"))
    bill_type = mock_bill_type(codigo_afip=3, descripcion="Nota de Crédito A")
    associated = _make_associated_bill(invoice_type_code=1)
    items = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('10'), 'precio_aplicado': Decimal('1000'), 'iva_rate': '10.5'}]
    bill_repo.create.return_value = _make_bill_mock()

    service.create_bill({
        'cliente': client, 'tipo_factura': bill_type,
        'fecha': date.today(), 'items': items,
        'factura_asociada': associated,
    })

    # total con IVA 10.5%: 10000 * 1.105 = 11050 → CC: 5000 - 11050 = -6050
    assert client.cuenta_corriente == Decimal("5000") - Decimal("11050.00")
    client_repo.update_balance.assert_called_once()


def test_create_bill_nc_pasa_cbte_asoc_a_arca():
    arca_result = {'numero_comprobante': 1, 'cae': '11111111111111', 'cae_vto': date(2026, 6, 30)}
    service, bill_repo, _, __, price_repo, arca = _make_service(arca_result=arca_result)
    client = mock_client()
    bill_type = mock_bill_type(codigo_afip=3, descripcion="Nota de Crédito A")
    associated = _make_associated_bill(cae='99999999999999', invoice_type_code=1)
    items = [{'producto': mock_product(), 'tipo_venta': mock_sale_type(), 'cantidad': Decimal('5'), 'precio_aplicado': Decimal('100'), 'iva_rate': '10.5'}]
    bill_repo.create.return_value = _make_bill_mock()

    service.create_bill({
        'cliente': client, 'tipo_factura': bill_type,
        'fecha': date.today(), 'items': items,
        'factura_asociada': associated,
    })

    call_kwargs = arca.emit_receipt.call_args[1]
    assert call_kwargs['cbte_asoc']['tipo'] == 1
    assert call_kwargs['cbte_asoc']['nro'] == 1


# ── Factura a partir de un remito ──────────────────────────────────────────────

def _make_delivery_note(client, total=Decimal("10000")):
    return mock_bill(cliente=client, total=total, tipo_factura=mock_bill_type(codigo_afip=None, descripcion="Remito"))


def _create_invoice_from_delivery_note(service, client, delivery_note, price_repo, bill_repo):
    items, entry = _make_items(qty=Decimal("10"), price=Decimal("1000"), iva_rate='10.5')
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_repo.create.return_value = _make_bill_mock()
    service.create_bill({
        'cliente': client, 'tipo_factura': mock_bill_type(codigo_afip=1, descripcion="Factura A"),
        'fecha': date.today(), 'items': items, 'factura_asociada': delivery_note,
    })


def test_create_factura_desde_remito_reemplaza_al_remito_en_cuenta_corriente():
    service, bill_repo, _, client_repo, price_repo, __ = _make_service()
    # La cuenta corriente ya tiene el remito de la mañana (10.000).
    client = mock_client(cuenta_corriente=Decimal("10000"))
    delivery_note = _make_delivery_note(client, total=Decimal("10000"))

    _create_invoice_from_delivery_note(service, client, delivery_note, price_repo, bill_repo)

    # Queda solo la factura: 10.000 + IVA 10,5%.
    assert client.cuenta_corriente == Decimal("11050.00")
    client_repo.update_balance.assert_called_once_with(client)


def test_create_factura_desde_remito_guarda_el_remito_asociado():
    service, bill_repo, _, __, price_repo, ___ = _make_service()
    client = mock_client()
    delivery_note = _make_delivery_note(client)

    _create_invoice_from_delivery_note(service, client, delivery_note, price_repo, bill_repo)

    _, kwargs = bill_repo.create.call_args
    assert kwargs['associated_bill'] is delivery_note


def test_create_factura_desde_remito_no_informa_el_remito_a_arca():
    service, bill_repo, _, __, price_repo, arca = _make_service()
    client = mock_client()
    delivery_note = _make_delivery_note(client)

    _create_invoice_from_delivery_note(service, client, delivery_note, price_repo, bill_repo)

    assert arca.emit_receipt.call_args[1]['cbte_asoc'] is None


def test_create_factura_sin_remito_suma_su_total_a_cuenta_corriente():
    service, bill_repo, _, __, price_repo, ___ = _make_service()
    client = mock_client(cuenta_corriente=Decimal("0"))
    items, entry = _make_items(qty=Decimal("10"), price=Decimal("1000"), iva_rate='10.5')
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_repo.create.return_value = _make_bill_mock()

    service.create_bill({'cliente': client, 'tipo_factura': mock_bill_type(codigo_afip=1), 'fecha': date.today(), 'items': items})

    assert client.cuenta_corriente == Decimal("11050.00")


def test_create_factura_asociada_a_otra_factura_raises():
    service, bill_repo, _, client_repo, price_repo, arca = _make_service()
    client = mock_client()
    invoice = mock_bill(cliente=client, cae='12345678901234', tipo_factura=mock_bill_type(codigo_afip=1))

    with pytest.raises(DeliveryNoteInvoiceValidationError, match='solo puede asociarse a un remito'):
        _create_invoice_from_delivery_note(service, client, invoice, price_repo, bill_repo)

    bill_repo.create.assert_not_called()
    client_repo.update_balance.assert_not_called()


def test_create_factura_desde_remito_de_otro_cliente_raises():
    service, bill_repo, _, __, price_repo, ___ = _make_service()
    client = mock_client()
    delivery_note = _make_delivery_note(mock_client())

    with pytest.raises(DeliveryNoteInvoiceValidationError, match='otro cliente'):
        _create_invoice_from_delivery_note(service, client, delivery_note, price_repo, bill_repo)

    bill_repo.create.assert_not_called()


def test_create_factura_desde_remito_ya_facturado_raises():
    service, bill_repo, _, __, price_repo, ___ = _make_service()
    client = mock_client()
    delivery_note = _make_delivery_note(client)
    delivery_note.comprobantes_asociados.exists.return_value = True

    with pytest.raises(DeliveryNoteInvoiceValidationError, match='ya fue facturado'):
        _create_invoice_from_delivery_note(service, client, delivery_note, price_repo, bill_repo)

    bill_repo.create.assert_not_called()


def test_create_remito_con_comprobante_asociado_raises():
    service, bill_repo, _, __, price_repo, ___ = _make_service()
    client = mock_client()
    items, entry = _make_items()
    price_repo.get_by_product_and_sale_type.return_value = entry

    with pytest.raises(DeliveryNoteInvoiceValidationError):
        service.create_bill({
            'cliente': client, 'tipo_factura': mock_bill_type(codigo_afip=None),
            'fecha': date.today(), 'items': items, 'factura_asociada': _make_delivery_note(client),
        })

    bill_repo.create.assert_not_called()


def test_update_remito_facturado_raises():
    service, bill_repo, _, client_repo, __, ___ = _make_service()
    delivery_note = mock_bill(cae=None)
    delivery_note.comprobantes_asociados.exists.return_value = True
    bill_repo.get_by_id.return_value = delivery_note

    with pytest.raises(DeliveryNoteAlreadyInvoicedException):
        service.update_bill(1, {'fecha': date.today()})

    bill_repo.save.assert_not_called()
    client_repo.update_balance.assert_not_called()


def test_delete_remito_facturado_raises():
    service, bill_repo, _, client_repo, __, ___ = _make_service()
    delivery_note = mock_bill(cae=None)
    delivery_note.comprobantes_asociados.exists.return_value = True
    bill_repo.get_by_id.return_value = delivery_note

    with pytest.raises(DeliveryNoteAlreadyInvoicedException):
        service.delete_bill(1)

    bill_repo.delete.assert_not_called()
    client_repo.update_balance.assert_not_called()


# ── Un solo guardado por alta (la Auditoría registra solo el Alta) ────────────

def test_create_remito_se_guarda_una_sola_vez():
    service, bill_repo, _, __, price_repo, ___ = _make_service()
    items, entry = _make_items()
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_repo.create.return_value = _make_bill_mock()
    bill_repo.get_last_receipt_number.return_value = 0

    service.create_bill({'cliente': mock_client(), 'tipo_factura': mock_bill_type(codigo_afip=None), 'fecha': date.today(), 'items': items})

    bill_repo.create.assert_called_once()
    bill_repo.save.assert_not_called()


def test_create_factura_electronica_se_guarda_una_sola_vez():
    service, bill_repo, _, __, price_repo, ___ = _make_service()
    items, entry = _make_items()
    price_repo.get_by_product_and_sale_type.return_value = entry
    bill_repo.create.return_value = _make_bill_mock()

    service.create_bill({'cliente': mock_client(), 'tipo_factura': mock_bill_type(codigo_afip=1), 'fecha': date.today(), 'items': items})

    bill_repo.create.assert_called_once()
    bill_repo.save.assert_not_called()


def test_create_factura_rechazada_por_arca_no_guarda_nada():
    service, bill_repo, bill_product_repo, client_repo, price_repo, ___ = _make_service(arca_raises=WSFEEmissionError("rechazo"))
    items, entry = _make_items()
    price_repo.get_by_product_and_sale_type.return_value = entry

    with pytest.raises(WSFEEmissionError):
        service.create_bill({'cliente': mock_client(), 'tipo_factura': mock_bill_type(codigo_afip=1), 'fecha': date.today(), 'items': items})

    bill_repo.create.assert_not_called()
    bill_product_repo.create_products.assert_not_called()
    client_repo.update_balance.assert_not_called()
