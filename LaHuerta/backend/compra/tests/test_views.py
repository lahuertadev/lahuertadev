import pytest
from decimal import Decimal
from unittest.mock import Mock

from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.request import Request
from rest_framework.parsers import JSONParser

from compra.models import Compra
from compra.views import BuyViewSet
from core.tests.factories import (
    make_check, make_check_state, make_client_check_use, make_own_check, make_payment_type, make_product, make_purchase, make_purchase_application, make_purchase_payment, make_supplier,
)

BULK_URL = '/buy/bulk/'


# ── Fixtures DB ────────────────────────────────────────────────────────────────

@pytest.fixture
def factory():
    return APIRequestFactory()


@pytest.fixture
def db_setup(db):
    return {
        'supplier_a': make_supplier(nombre='Proveedor A'),
        'supplier_b': make_supplier(nombre='Proveedor B'),
        'product_1': make_product(descripcion='Tomate Test'),
        'product_2': make_product(descripcion='Lechuga Test'),
    }


def _item(product, box_price='1000.00'):
    return {
        'producto': product.id,
        'cantidad_producto': 1,
        'precio_bulto': box_price,
        'precio_unitario': box_price,
    }


def _post_bulk(factory, data):
    view = BuyViewSet.as_view({'post': 'bulk_create'})
    request = factory.post(BULK_URL, data, format='json')
    force_authenticate(request, user=Mock(is_authenticated=True))
    return view(request)


# ── Tests: bulk_create ─────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestBuyBulkCreate:

    def test_todas_validas_crea_una_compra_por_proveedor(self, factory, db_setup):
        response = _post_bulk(factory, {
            'fecha': '2024-05-10',
            'compras': [
                {'proveedor': db_setup['supplier_a'].id, 'items': [_item(db_setup['product_1'], '1000.00')]},
                {'proveedor': db_setup['supplier_b'].id, 'items': [_item(db_setup['product_1'], '500.00'), _item(db_setup['product_2'], '200.00')]},
            ],
        })

        assert response.status_code == 201
        assert response.data['errores'] == []
        assert [created['index'] for created in response.data['creadas']] == [0, 1]
        assert Compra.objects.filter(fecha='2024-05-10').count() == 2

        buy_b = Compra.objects.get(proveedor=db_setup['supplier_b'])
        assert buy_b.importe == Decimal('700.00')

    def test_todas_las_compras_usan_la_fecha_de_la_carga(self, factory, db_setup):
        _post_bulk(factory, {
            'fecha': '2024-05-10',
            'compras': [
                {'proveedor': db_setup['supplier_a'].id, 'fecha': '2020-01-01', 'items': [_item(db_setup['product_1'])]},
            ],
        })

        assert Compra.objects.get(proveedor=db_setup['supplier_a']).fecha.isoformat() == '2024-05-10'

    def test_actualiza_cc_de_cada_proveedor(self, factory, db_setup):
        _post_bulk(factory, {
            'fecha': '2024-05-10',
            'compras': [
                {'proveedor': db_setup['supplier_a'].id, 'senia': '100.00', 'items': [_item(db_setup['product_1'], '1000.00')]},
                {'proveedor': db_setup['supplier_b'].id, 'items': [_item(db_setup['product_1'], '500.00')]},
            ],
        })

        db_setup['supplier_a'].refresh_from_db()
        db_setup['supplier_b'].refresh_from_db()
        assert db_setup['supplier_a'].cuenta_corriente == Decimal('900.00')
        assert db_setup['supplier_b'].cuenta_corriente == Decimal('500.00')

    def test_una_invalida_guarda_las_validas_y_responde_207(self, factory, db_setup):
        response = _post_bulk(factory, {
            'fecha': '2024-05-10',
            'compras': [
                {'proveedor': db_setup['supplier_a'].id, 'items': [_item(db_setup['product_1'])]},
                {'proveedor': db_setup['supplier_b'].id, 'items': []},
            ],
        })

        assert response.status_code == 207
        assert [created['index'] for created in response.data['creadas']] == [0]
        assert [error['index'] for error in response.data['errores']] == [1]
        assert response.data['errores'][0]['errores']['non_field_errors'] == [
            'Cargá el importe de la compra o el detalle de productos.'
        ]
        assert Compra.objects.count() == 1

    def test_todas_invalidas_responde_400_sin_guardar(self, factory, db_setup):
        response = _post_bulk(factory, {
            'fecha': '2024-05-10',
            'compras': [
                {'proveedor': db_setup['supplier_a'].id, 'items': []},
                {'proveedor': 99999, 'items': [_item(db_setup['product_1'])]},
            ],
        })

        assert response.status_code == 400
        assert response.data['creadas'] == []
        assert [error['index'] for error in response.data['errores']] == [0, 1]
        assert Compra.objects.count() == 0

    def test_error_al_guardar_se_informa_por_compra_sin_exponer_la_excepcion(self, factory, db_setup):
        service = Mock()
        service.create_bulk_buys.return_value = ([], [(0, Exception('Duplicate entry for key PRIMARY'))])
        viewset = BuyViewSet(service=service)
        payload = {
            'fecha': '2024-05-10',
            'compras': [{'proveedor': db_setup['supplier_a'].id, 'items': [_item(db_setup['product_1'])]}],
        }

        response = viewset.bulk_create(
            Request(factory.post(BULK_URL, payload, format='json'), parsers=[JSONParser()])
        )

        assert response.status_code == 400
        assert response.data['errores'] == [{'index': 0, 'errores': {'detail': 'Error al guardar la compra.'}}]

    def test_error_inesperado_responde_500(self, factory, db_setup):
        service = Mock()
        service.create_bulk_buys.side_effect = Exception('boom')
        viewset = BuyViewSet(service=service)
        payload = {
            'fecha': '2024-05-10',
            'compras': [{'proveedor': db_setup['supplier_a'].id, 'items': [_item(db_setup['product_1'])]}],
        }

        response = viewset.bulk_create(
            Request(factory.post(BULK_URL, payload, format='json'), parsers=[JSONParser()])
        )

        assert response.status_code == 500
        assert response.data['detail'] == 'Error al registrar la carga masiva de compras.'

    def test_proveedor_repetido_rechaza_la_carga(self, factory, db_setup):
        response = _post_bulk(factory, {
            'fecha': '2024-05-10',
            'compras': [
                {'proveedor': db_setup['supplier_a'].id, 'items': [_item(db_setup['product_1'])]},
                {'proveedor': db_setup['supplier_a'].id, 'items': [_item(db_setup['product_2'])]},
            ],
        })

        assert response.status_code == 400
        assert 'compras' in response.data
        assert Compra.objects.count() == 0

    def test_mismo_producto_en_distintos_proveedores_es_valido(self, factory, db_setup):
        response = _post_bulk(factory, {
            'fecha': '2024-05-10',
            'compras': [
                {'proveedor': db_setup['supplier_a'].id, 'items': [_item(db_setup['product_1'])]},
                {'proveedor': db_setup['supplier_b'].id, 'items': [_item(db_setup['product_1'])]},
            ],
        })

        assert response.status_code == 201

    def test_sin_compras_responde_400(self, factory, db_setup):
        response = _post_bulk(factory, {'fecha': '2024-05-10', 'compras': []})

        assert response.status_code == 400
        assert 'compras' in response.data

    def test_sin_fecha_responde_400(self, factory, db_setup):
        response = _post_bulk(factory, {
            'compras': [{'proveedor': db_setup['supplier_a'].id, 'items': [_item(db_setup['product_1'])]}],
        })

        assert response.status_code == 400
        assert 'fecha' in response.data


# ── Tests: create ──────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestBuyCreate:

    def test_error_inesperado_responde_500_sin_exponer_la_excepcion(self, factory, db_setup):
        service = Mock()
        service.create_buy.side_effect = Exception('Duplicate entry for key PRIMARY')
        viewset = BuyViewSet(service=service)
        payload = {
            'proveedor': db_setup['supplier_a'].id,
            'fecha': '2024-05-10',
            'items': [_item(db_setup['product_1'])],
        }

        response = viewset.create(
            Request(factory.post('/buy/', payload, format='json'), parsers=[JSONParser()])
        )

        assert response.status_code == 500
        assert response.data['detail'] == 'Error al crear la compra.'


# ── Tests: update con pagos (DEV-141) ──────────────────────────────────────────

@pytest.mark.django_db
class TestBuyUpdateSupplierChange:

    MESSAGE = (
        'No se puede cambiar el proveedor: la compra ya tiene pagos registrados. '
        'Eliminá esos pagos primero.'
    )

    @pytest.mark.parametrize('method, action', [('put', 'update'), ('patch', 'partial_update')])
    def test_cambio_de_proveedor_con_pagos_responde_400(self, factory, db_setup, method, action):
        from compra.exceptions import BuySupplierChangeBlockedException
        service = Mock()
        service.update_buy.side_effect = BuySupplierChangeBlockedException(self.MESSAGE)
        viewset = BuyViewSet(service=service)
        request = getattr(factory, method)('/buy/1/', {'proveedor': db_setup['supplier_b'].id}, format='json')

        response = getattr(viewset, action)(Request(request, parsers=[JSONParser()]), pk=1)

        assert response.status_code == 400
        assert response.data['detail'] == self.MESSAGE


# ── Tests: retrieve ────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_retrieve_expone_los_pagos_de_la_compra_con_lo_aplicado(factory):
    supplier = make_supplier()
    buy = make_purchase(importe=Decimal('2000.00'), proveedor=supplier)
    cash = make_payment_type(descripcion='Efectivo')
    first = make_purchase_payment(compra=buy, importe_abonado=Decimal('500.00'), tipo_pago=cash, fecha_pago='2026-10-01')
    # Un pago de varias compras: a esta solo le aplica una parte.
    second = make_purchase_payment(
        proveedor=supplier, compra=None, importe_abonado=Decimal('3000.00'), tipo_pago=cash, fecha_pago='2026-10-05',
    )
    make_purchase_application(pago_compra=second, compra=buy, importe=Decimal('700.00'))
    make_purchase_application(pago_compra=second, compra=make_purchase(proveedor=supplier), importe=Decimal('2300.00'))

    response = BuyViewSet().retrieve(Request(factory.get(f'/buy/{buy.id}/'), parsers=[JSONParser()]), pk=buy.id)

    assert response.status_code == 200
    assert [(p['id'], p['importe_abonado'], p['importe_aplicado'], p['tipo_pago']) for p in response.data['payments']] == [
        (first.id, Decimal('500.00'), Decimal('500.00'), 'Efectivo'),
        (second.id, Decimal('3000.00'), Decimal('700.00'), 'Efectivo'),
    ]
    assert response.data['outstanding_balance'] == Decimal('800.00')
    assert response.data['payment_status'] == 'PARCIAL'


def _retrieve_payments(factory, buy):
    response = BuyViewSet().retrieve(Request(factory.get(f'/buy/{buy.id}/'), parsers=[JSONParser()]), pk=buy.id)
    return response.data['payments']


@pytest.mark.django_db
def test_retrieve_pago_sin_cheques_caidos_no_tiene_fallen_check(factory):
    buy = make_purchase()
    make_purchase_payment(compra=buy)

    assert _retrieve_payments(factory, buy)[0]['fallen_check'] is None


@pytest.mark.django_db
def test_retrieve_pago_con_cheque_de_cliente_rechazado(factory):
    buy = make_purchase()
    payment = make_purchase_payment(compra=buy)
    make_client_check_use(pago_compra=payment, cheque=make_check(estado=make_check_state(descripcion='RECHAZADO')))

    assert _retrieve_payments(factory, buy)[0]['fallen_check'] == 'RECHAZADO'


@pytest.mark.django_db
def test_retrieve_pago_con_cheque_de_cliente_en_cartera_no_tiene_fallen_check(factory):
    buy = make_purchase()
    payment = make_purchase_payment(compra=buy)
    make_client_check_use(pago_compra=payment, cheque=make_check(estado=make_check_state(descripcion='ENDOSADO')))

    assert _retrieve_payments(factory, buy)[0]['fallen_check'] is None


@pytest.mark.django_db
@pytest.mark.parametrize('own_check_state', ['RECHAZADO', 'ANULADO'])
def test_retrieve_pago_con_cheque_propio_caido(factory, own_check_state):
    buy = make_purchase()
    make_purchase_payment(compra=buy, cheque_propio=make_own_check(estado=own_check_state))

    assert _retrieve_payments(factory, buy)[0]['fallen_check'] == own_check_state


@pytest.mark.django_db
def test_retrieve_compra_sin_pagos_tiene_lista_vacia(factory):
    buy = make_purchase()

    response = BuyViewSet().retrieve(Request(factory.get(f'/buy/{buy.id}/'), parsers=[JSONParser()]), pk=buy.id)

    assert response.data['payments'] == []
    assert response.data['payment_status'] == 'PENDIENTE'


@pytest.mark.django_db
def test_list_no_expone_los_pagos(factory):
    make_purchase()

    response = BuyViewSet().list(Request(factory.get('/buy/'), parsers=[JSONParser()]))

    assert 'payments' not in response.data[0]


@pytest.mark.django_db
def test_list_filtra_por_proveedor_puesto_o_nombre(factory):
    salvita = make_supplier(nombre='Salvita')
    buy = make_purchase(proveedor=salvita)
    make_purchase()

    response = BuyViewSet().list(Request(factory.get('/buy/', {'supplier': 'Salvita'}), parsers=[JSONParser()]))

    assert response.status_code == 200
    assert [item['id'] for item in response.data] == [buy.id]


@pytest.mark.django_db
def test_list_filtra_por_estado_de_pago(factory):
    unpaid = make_purchase(importe=Decimal('1000.00'))
    paid = make_purchase(importe=Decimal('1000.00'))
    make_purchase_payment(compra=paid, importe_abonado=Decimal('1000.00'))

    unpaid_response = BuyViewSet().list(Request(factory.get('/buy/', {'payment_status': 'por_pagar'}), parsers=[JSONParser()]))
    paid_response = BuyViewSet().list(Request(factory.get('/buy/', {'payment_status': 'abonadas'}), parsers=[JSONParser()]))

    assert [item['id'] for item in unpaid_response.data] == [unpaid.id]
    assert [item['id'] for item in paid_response.data] == [paid.id]


@pytest.mark.django_db
def test_list_estado_de_pago_invalido_se_rechaza(factory):
    from rest_framework.exceptions import ValidationError
    with pytest.raises(ValidationError):
        BuyViewSet().list(Request(factory.get('/buy/', {'payment_status': 'otro'}), parsers=[JSONParser()]))


# ── Tests: cancel (DEV-159) ────────────────────────────────────────────────────

def _cancel(factory, buy_id, data=None):
    view = BuyViewSet.as_view({'post': 'cancel'})
    request = factory.post(f'/buy/{buy_id}/cancel/', data if data is not None else {'motivo': 'Se cargó dos veces'}, format='json')
    force_authenticate(request, user=Mock(is_authenticated=True))
    return view(request, pk=buy_id)


def _payment_detail(factory, payment_id):
    from pago_compra.views import PurchasePaymentViewSet
    view = PurchasePaymentViewSet.as_view({'get': 'retrieve'})
    request = factory.get(f'/purchase-payment/{payment_id}/')
    force_authenticate(request, user=Mock(is_authenticated=True))
    return view(request, pk=payment_id).data


def _balance(supplier):
    supplier.refresh_from_db()
    return supplier.cuenta_corriente


@pytest.mark.django_db
class TestBuyCancel:

    def test_sin_pagos_la_anula_y_baja_la_deuda(self, factory):
        supplier = make_supplier(cuenta_corriente=Decimal('1000.00'))
        buy = make_purchase(importe=Decimal('1000.00'), proveedor=supplier)

        response = _cancel(factory, buy.id)

        assert response.status_code == 200
        assert response.data['estado_compra'] == 'ANULADA'
        assert response.data['fecha_anulacion'] is not None
        assert response.data['motivo_anulacion'] == 'Se cargó dos veces'
        assert response.data['outstanding_balance'] == Decimal('0')
        assert _balance(supplier) == Decimal('0.00')
        assert Compra.objects.filter(id=buy.id).exists()

    def test_con_senia_baja_solo_la_deuda_neta(self, factory):
        supplier = make_supplier(cuenta_corriente=Decimal('700.00'))
        buy = make_purchase(importe=Decimal('1000.00'), senia=Decimal('300.00'), proveedor=supplier)

        _cancel(factory, buy.id)

        assert _balance(supplier) == Decimal('0.00')

    def test_con_un_pago_vigente_que_la_cubre_entera_el_pago_queda_a_cuenta(self, factory):
        # La CC era $0 (compra de $1000 y pago de $1000): queda a favor, -$1000.
        supplier = make_supplier(cuenta_corriente=Decimal('0.00'))
        buy = make_purchase(importe=Decimal('1000.00'), proveedor=supplier)
        payment = make_purchase_payment(compra=buy, importe_abonado=Decimal('1000.00'))

        _cancel(factory, buy.id)

        assert _balance(supplier) == Decimal('-1000.00')
        detail = _payment_detail(factory, payment.id)
        assert detail['estado_pago'] == 'VIGENTE'
        assert detail['importe_abonado'] == '1000.00'
        assert detail['importe_a_cuenta'] == Decimal('1000.00')
        # La compra sigue en el pago como registro.
        assert [(item['id'], item['estado_compra']) for item in detail['compras']] == [(buy.id, 'ANULADA')]

    def test_con_un_pago_de_varias_compras_solo_pasa_a_cuenta_lo_de_la_anulada(self, factory):
        supplier = make_supplier()
        buy = make_purchase(importe=Decimal('600.00'), proveedor=supplier, fecha='2026-01-05')
        other = make_purchase(importe=Decimal('900.00'), proveedor=supplier, fecha='2026-01-10')
        payment = make_purchase_payment(proveedor=supplier, compra=None, importe_abonado=Decimal('1500.00'))
        make_purchase_application(pago_compra=payment, compra=buy, importe=Decimal('600.00'))
        make_purchase_application(pago_compra=payment, compra=other, importe=Decimal('900.00'))

        _cancel(factory, buy.id)

        detail = _payment_detail(factory, payment.id)
        assert detail['importe_a_cuenta'] == Decimal('600.00')
        assert [(item['id'], item['estado_compra']) for item in detail['compras']] == [
            (buy.id, 'ANULADA'), (other.id, 'VIGENTE'),
        ]
        # La otra compra sigue abonada por el pago.
        other_detail = BuyViewSet().retrieve(Request(factory.get(f'/buy/{other.id}/'), parsers=[JSONParser()]), pk=other.id)
        assert other_detail.data['payment_status'] == 'ABONADO'

    def test_con_un_pago_anulado_no_lo_toca(self, factory):
        # Ejemplo del ticket: compra de $500.000, pago vigente de $300.000 y uno anulado de $200.000.
        supplier = make_supplier(cuenta_corriente=Decimal('200000.00'))
        buy = make_purchase(importe=Decimal('500000.00'), proveedor=supplier)
        current = make_purchase_payment(compra=buy, importe_abonado=Decimal('300000.00'))
        cancelled = make_purchase_payment(compra=buy, importe_abonado=Decimal('200000.00'), estado_pago='ANULADO')

        response = _cancel(factory, buy.id)

        assert _balance(supplier) == Decimal('-300000.00')
        assert _payment_detail(factory, current.id)['importe_a_cuenta'] == Decimal('300000.00')
        cancelled_detail = _payment_detail(factory, cancelled.id)
        assert cancelled_detail['estado_pago'] == 'ANULADO'
        assert cancelled_detail['importe_abonado'] == '200000.00'
        # La compra conserva como registro lo que le aplicó cada pago.
        assert [(item['id'], item['importe_aplicado'], item['estado_pago']) for item in response.data['payments']] == [
            (current.id, Decimal('300000.00'), 'VIGENTE'),
            (cancelled.id, Decimal('200000.00'), 'ANULADO'),
        ]

    def test_un_pago_con_parte_a_cuenta_se_puede_aplicar_despues_a_otra_compra(self, factory):
        from pago_compra.views import PurchasePaymentViewSet
        supplier = make_supplier()
        buy = make_purchase(importe=Decimal('1000.00'), proveedor=supplier)
        payment = make_purchase_payment(compra=buy, importe_abonado=Decimal('1000.00'))
        _cancel(factory, buy.id)
        right_buy = make_purchase(importe=Decimal('1000.00'), proveedor=supplier)

        view = PurchasePaymentViewSet.as_view({'put': 'update'})
        request = factory.put(f'/purchase-payment/{payment.id}/', {
            'fecha_pago': '2026-01-15',
            'compras': [{'compra': right_buy.id, 'importe': '1000.00'}],
        }, format='json')
        force_authenticate(request, user=Mock(is_authenticated=True))
        response = view(request, pk=payment.id)

        assert response.status_code == 200
        assert response.data['importe_a_cuenta'] == Decimal('0.00')
        # La compra anulada sigue en el pago como registro, con lo que le había aplicado.
        assert [(item['id'], item['importe_aplicado'], item['estado_compra']) for item in response.data['compras']] == [
            (buy.id, Decimal('1000.00'), 'ANULADA'), (right_buy.id, Decimal('1000.00'), 'VIGENTE'),
        ]

    def test_dos_veces_devuelve_400_y_no_toca_la_cuenta_corriente(self, factory):
        supplier = make_supplier(cuenta_corriente=Decimal('1000.00'))
        buy = make_purchase(importe=Decimal('1000.00'), proveedor=supplier)
        _cancel(factory, buy.id)

        response = _cancel(factory, buy.id, {'motivo': 'Otra vez'})

        assert response.status_code == 400
        assert response.data['detail'] == 'La compra ya está anulada.'
        assert _balance(supplier) == Decimal('0.00')

    @pytest.mark.parametrize('data', [{}, {'motivo': ''}, {'motivo': '   '}, {'motivo': 'x' * 201}])
    def test_sin_motivo_valido_devuelve_400_y_no_la_anula(self, factory, data):
        buy = make_purchase()

        response = _cancel(factory, buy.id, data)

        assert response.status_code == 400
        assert 'motivo' in response.data
        buy.refresh_from_db()
        assert buy.estado_compra == 'VIGENTE'

    def test_inexistente_devuelve_404(self, factory):
        response = _cancel(factory, 999999)

        assert response.status_code == 404

    def test_una_compra_anulada_no_se_puede_editar(self, factory):
        buy = make_purchase()
        _cancel(factory, buy.id)
        request = factory.patch(f'/buy/{buy.id}/', {'fecha': '2026-03-01'}, format='json')

        response = BuyViewSet().partial_update(Request(request, parsers=[JSONParser()]), pk=buy.id)

        assert response.status_code == 400
        assert response.data['detail'] == 'No se puede editar una compra anulada.'

    def test_no_se_puede_eliminar(self, factory):
        view = BuyViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update'})
        buy = make_purchase()
        request = factory.delete(f'/buy/{buy.id}/')
        force_authenticate(request, user=Mock(is_authenticated=True))

        assert view(request, pk=buy.id).status_code == 405
        assert Compra.objects.filter(id=buy.id).exists()


@pytest.mark.django_db
def test_list_solapa_anuladas_trae_las_anuladas_con_su_motivo(factory):
    current = make_purchase()
    cancelled = make_purchase(estado_compra='ANULADA', motivo_anulacion='Se cargó dos veces')

    current_ids = [item['id'] for item in BuyViewSet().list(Request(factory.get('/buy/'), parsers=[JSONParser()])).data]
    response = BuyViewSet().list(Request(factory.get('/buy/', {'payment_status': 'anuladas'}), parsers=[JSONParser()]))

    assert current.id in current_ids and cancelled.id not in current_ids
    assert [(item['id'], item['motivo_anulacion']) for item in response.data] == [(cancelled.id, 'Se cargó dos veces')]


@pytest.mark.django_db
def test_list_informa_los_pagos_vigentes_de_cada_compra(factory):
    supplier = make_supplier()
    buy = make_purchase(importe=Decimal('1000.00'), proveedor=supplier)
    current = make_purchase_payment(compra=buy, importe_abonado=Decimal('400.00'))
    make_purchase_payment(compra=buy, importe_abonado=Decimal('300.00'), estado_pago='ANULADO')

    response = BuyViewSet().list(Request(factory.get('/buy/', {'proveedor_id': supplier.id}), parsers=[JSONParser()]))

    assert response.data[0]['current_payments'] == [{'id': current.id, 'importe_aplicado': Decimal('400.00')}]


# ── Tests: movimientos de cuenta corriente en el detalle ──────────────────────

def _post_buy(factory, data):
    view = BuyViewSet.as_view({'post': 'create'})
    request = factory.post('/buy/', data, format='json')
    force_authenticate(request, user=Mock(is_authenticated=True))
    return view(request)


def _buy_detail(factory, buy_id):
    view = BuyViewSet.as_view({'get': 'retrieve'})
    request = factory.get(f'/buy/{buy_id}/')
    force_authenticate(request, user=Mock(is_authenticated=True))
    return view(request, pk=buy_id).data


def _movement_summary(movements):
    return [(m['tipo'], m['saldo_anterior'], m['importe'], m['saldo_posterior']) for m in movements]


@pytest.mark.django_db
class TestBuyAccountMovements:

    def test_el_detalle_muestra_la_cuenta_corriente_antes_y_despues_de_la_compra(self, factory, db_setup):
        supplier = db_setup['supplier_a']
        supplier.cuenta_corriente = Decimal('2730000.00')
        supplier.save()

        created = _post_buy(factory, {
            'proveedor': supplier.id, 'fecha': '2026-12-02', 'items': [_item(db_setup['product_1'], '450000.00')],
        })
        detail = _buy_detail(factory, created.data['id'])

        assert _movement_summary(detail['account_movements']) == [
            ('COMPRA', '2730000.00', '450000.00', '3180000.00'),
        ]
        movement = detail['account_movements'][0]
        assert movement['descripcion'] == 'Compra'
        assert movement['fecha'] == '2026-12-02'
        assert movement['numero_cheque'] is None
        assert _balance(supplier) == Decimal('3180000.00')

    def test_la_anulacion_se_suma_como_otro_movimiento_sin_cambiar_el_de_la_compra(self, factory, db_setup):
        supplier = db_setup['supplier_a']
        created = _post_buy(factory, {
            'proveedor': supplier.id, 'fecha': '2026-12-02', 'items': [_item(db_setup['product_1'], '1000.00')],
        })

        _cancel(factory, created.data['id'])
        detail = _buy_detail(factory, created.data['id'])

        assert _movement_summary(detail['account_movements']) == [
            ('COMPRA', '0.00', '1000.00', '1000.00'),
            ('ANULACION_COMPRA', '1000.00', '-1000.00', '0.00'),
        ]

    def test_una_compra_cargada_sin_movimientos_registrados_no_tiene_movimientos(self, factory):
        buy = make_purchase()

        assert _buy_detail(factory, buy.id)['account_movements'] == []

    def test_el_listado_no_expone_los_movimientos(self, factory):
        make_purchase()

        response = BuyViewSet().list(Request(factory.get('/buy/'), parsers=[JSONParser()]))

        assert 'account_movements' not in response.data[0]


# ── Tests: compra solo con el importe total ───────────────────────────────────

def _patch_buy(factory, buy_id, data):
    view = BuyViewSet.as_view({'patch': 'partial_update'})
    request = factory.patch(f'/buy/{buy_id}/', data, format='json')
    force_authenticate(request, user=Mock(is_authenticated=True))
    return view(request, pk=buy_id)


@pytest.mark.django_db
class TestBuyTotalOnly:

    def test_crea_la_compra_solo_con_el_importe_y_sin_productos(self, factory, db_setup):
        supplier = db_setup['supplier_a']

        response = _post_buy(factory, {
            'proveedor': supplier.id, 'fecha': '2026-12-10', 'importe': '2000000.00', 'senia': '200000.00',
        })

        assert response.status_code == 201
        assert response.data['importe'] == '2000000.00'
        assert response.data['items'] == []
        assert _balance(supplier) == Decimal('1800000.00')

    def test_con_productos_el_importe_se_sigue_calculando(self, factory, db_setup):
        response = _post_buy(factory, {
            'proveedor': db_setup['supplier_a'].id, 'fecha': '2026-12-10',
            'items': [_item(db_setup['product_1'], '300.00'), _item(db_setup['product_2'], '200.00')],
        })

        assert response.status_code == 201
        assert response.data['importe'] == '500.00'
        assert len(response.data['items']) == 2

    def test_importe_y_productos_juntos_se_rechaza(self, factory, db_setup):
        response = _post_buy(factory, {
            'proveedor': db_setup['supplier_a'].id, 'fecha': '2026-12-10', 'importe': '500.00',
            'items': [_item(db_setup['product_1'])],
        })

        assert response.status_code == 400
        assert 'no los dos' in str(response.data['non_field_errors'][0])
        assert not Compra.objects.exists()

    @pytest.mark.parametrize('extra', [{}, {'items': []}])
    def test_sin_importe_ni_productos_se_rechaza(self, factory, db_setup, extra):
        response = _post_buy(factory, {'proveedor': db_setup['supplier_a'].id, 'fecha': '2026-12-10', **extra})

        assert response.status_code == 400
        assert response.data['non_field_errors'][0] == 'Cargá el importe de la compra o el detalle de productos.'

    @pytest.mark.parametrize('amount', ['0', '-10.00'])
    def test_importe_cero_o_negativo_se_rechaza(self, factory, db_setup, amount):
        response = _post_buy(factory, {'proveedor': db_setup['supplier_a'].id, 'fecha': '2026-12-10', 'importe': amount})

        assert response.status_code == 400
        assert 'importe' in response.data

    def test_la_carga_masiva_acepta_compras_solo_con_el_importe(self, factory, db_setup):
        response = _post_bulk(factory, {
            'fecha': '2026-12-10',
            'compras': [
                {'proveedor': db_setup['supplier_a'].id, 'importe': '2000000.00'},
                {'proveedor': db_setup['supplier_b'].id, 'items': [_item(db_setup['product_1'], '350.00')]},
            ],
        })

        assert response.status_code == 201
        assert Compra.objects.get(proveedor=db_setup['supplier_a']).importe == Decimal('2000000.00')
        assert Compra.objects.get(proveedor=db_setup['supplier_b']).importe == Decimal('350.00')

    def test_editar_con_importe_quita_el_detalle_y_ajusta_la_cuenta_corriente(self, factory, db_setup):
        supplier = db_setup['supplier_a']
        created = _post_buy(factory, {
            'proveedor': supplier.id, 'fecha': '2026-12-10', 'items': [_item(db_setup['product_1'], '1000.00')],
        })

        response = _patch_buy(factory, created.data['id'], {'importe': '1500.00', 'items': []})

        assert response.status_code == 200
        assert response.data['importe'] == '1500.00'
        assert response.data['items'] == []
        assert _balance(supplier) == Decimal('1500.00')

    def test_editar_una_compra_solo_total_cargandole_el_detalle(self, factory, db_setup):
        supplier = db_setup['supplier_a']
        created = _post_buy(factory, {'proveedor': supplier.id, 'fecha': '2026-12-10', 'importe': '1000.00'})

        response = _patch_buy(factory, created.data['id'], {'items': [_item(db_setup['product_1'], '800.00')]})

        assert response.status_code == 200
        assert response.data['importe'] == '800.00'
        assert len(response.data['items']) == 1
        assert _balance(supplier) == Decimal('800.00')

    def test_editar_con_importe_y_productos_juntos_se_rechaza(self, factory, db_setup):
        created = _post_buy(factory, {'proveedor': db_setup['supplier_a'].id, 'fecha': '2026-12-10', 'importe': '1000.00'})

        response = _patch_buy(factory, created.data['id'], {'importe': '500.00', 'items': [_item(db_setup['product_1'])]})

        assert response.status_code == 400
        assert Compra.objects.get(id=created.data['id']).importe == Decimal('1000.00')

    def test_editar_dejando_el_detalle_vacio_sin_importe_se_rechaza(self, factory, db_setup):
        created = _post_buy(factory, {
            'proveedor': db_setup['supplier_a'].id, 'fecha': '2026-12-10', 'items': [_item(db_setup['product_1'])],
        })

        response = _patch_buy(factory, created.data['id'], {'items': []})

        assert response.status_code == 400
        assert 'items' in response.data
