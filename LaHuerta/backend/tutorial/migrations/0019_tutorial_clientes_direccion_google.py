from django.db import migrations

# DEV-162: la dirección del cliente se busca con Google. Los pasos de Provincia, Municipio y
# Localidad (de facturación y de entrega) pasan a ser uno por dirección: el buscador.

TUTORIAL_KEY = 'clients'
ROUTE = '/client/create'

OLD_BILLING = [
    {'elemento': 'client-province', 'titulo': 'Provincia', 'descripcion': 'Elegí la provincia del cliente.'},
    {'elemento': 'client-city', 'titulo': 'Municipio', 'descripcion': 'Elegí el municipio. La lista se carga según la provincia.'},
    {'elemento': 'client-district', 'titulo': 'Localidad', 'descripcion': 'Elegí la localidad.'},
]
OLD_DELIVERY = [
    {'elemento': 'client-delivery-province', 'titulo': 'Provincia de entrega', 'descripcion': 'Elegí la provincia donde se entrega.'},
    {'elemento': 'client-delivery-city', 'titulo': 'Municipio de entrega', 'descripcion': 'Elegí el municipio. La lista se carga según la provincia.'},
    {'elemento': 'client-delivery-district', 'titulo': 'Localidad de entrega', 'descripcion': 'Elegí la localidad.'},
]
OLD_DELIVERY_ADDRESS = {
    'titulo': 'Dirección de entrega',
    'descripcion': 'Escribí la calle y el número donde se entrega. Después tocá Continuar.',
    'condicion': 'filled',
    'confirmar': True,
}

BILLING_ADDRESS = {
    'elemento': 'client-address',
    'titulo': 'Dirección',
    'descripcion': (
        'Escribí la calle y el número y elegí la dirección entre las sugerencias: la localidad, la provincia y el mapa '
        'se completan solos. En el mapa podés mover el pin. Si no la encontrás, tocá "Cargala a mano".'
    ),
    'avance': 'check',
    'condicion': 'complete',
}
DELIVERY_ADDRESS = {
    'titulo': 'Dirección de entrega',
    'descripcion': 'Buscá y elegí la dirección donde se entrega, igual que la de facturación.',
    'condicion': 'complete',
    'confirmar': False,
}
DELIVERY_ADDRESS_ELEMENT = 'client-delivery-address'


def renumber(TutorialPaso, tutorial):
    # Deja el orden correlativo. De menor a mayor, ningún paso toma un orden que siga ocupado.
    for index, step in enumerate(TutorialPaso.objects.filter(tutorial=tutorial).order_by('orden'), start=1):
        if step.orden != index:
            step.orden = index
            step.save(update_fields=['orden'])


def shift_steps(TutorialPaso, tutorial, after, offset):
    # Uno por uno y en el orden que no repite (tutorial, orden) en ningún momento.
    steps = TutorialPaso.objects.filter(tutorial=tutorial, orden__gt=after)
    for step in steps.order_by('-orden' if offset > 0 else 'orden'):
        step.orden += offset
        step.save(update_fields=['orden'])


def use_address_search(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.filter(clave=TUTORIAL_KEY).first()
    province = TutorialPaso.objects.filter(tutorial=tutorial, elemento='client-province').first() if tutorial else None
    if not province:
        return
    billing_order = province.orden
    old_elements = [step['elemento'] for step in OLD_BILLING + OLD_DELIVERY]
    TutorialPaso.objects.filter(tutorial=tutorial, elemento__in=old_elements).delete()
    TutorialPaso.objects.create(tutorial=tutorial, orden=billing_order, ruta=ROUTE, **BILLING_ADDRESS)
    TutorialPaso.objects.filter(tutorial=tutorial, elemento=DELIVERY_ADDRESS_ELEMENT).update(**DELIVERY_ADDRESS)
    renumber(TutorialPaso, tutorial)


def use_district_selects(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.filter(clave=TUTORIAL_KEY).first()
    address = TutorialPaso.objects.filter(tutorial=tutorial, elemento=BILLING_ADDRESS['elemento']).first() if tutorial else None
    if not address:
        return
    billing_order = address.orden
    address.delete()
    shift_steps(TutorialPaso, tutorial, billing_order - 1, len(OLD_BILLING))
    TutorialPaso.objects.bulk_create([
        TutorialPaso(tutorial=tutorial, orden=billing_order + index, ruta=ROUTE, avance='check', condicion='filled', **step)
        for index, step in enumerate(OLD_BILLING)
    ])

    delivery = TutorialPaso.objects.filter(tutorial=tutorial, elemento=DELIVERY_ADDRESS_ELEMENT).first()
    if not delivery:
        return
    delivery_order = delivery.orden
    shift_steps(TutorialPaso, tutorial, delivery_order - 1, len(OLD_DELIVERY))
    TutorialPaso.objects.bulk_create([
        TutorialPaso(tutorial=tutorial, orden=delivery_order + index, ruta=ROUTE, avance='check', condicion='filled', opcional=True, **step)
        for index, step in enumerate(OLD_DELIVERY)
    ])
    TutorialPaso.objects.filter(tutorial=tutorial, elemento=DELIVERY_ADDRESS_ELEMENT).update(**OLD_DELIVERY_ADDRESS)


class Migration(migrations.Migration):

    dependencies = [
        ('tutorial', '0018_tutorial_compras_sena_sin_interruptor'),
    ]

    operations = [
        migrations.RunPython(use_address_search, use_district_selects),
    ]
