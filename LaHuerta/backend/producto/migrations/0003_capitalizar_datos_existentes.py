from django.db import migrations
from core.text import capitalize_words

FIELD = 'descripcion'


def capitalize_existing(apps, schema_editor):
    '''
    Normaliza con capitalize_words la descripción de los productos ya cargados.
    Si al normalizarla dos registros quedaran iguales, esos registros no se modifican
    y se informan para revisarlos a mano.
    '''
    Model = apps.get_model('producto', 'Producto')
    rows = list(Model.objects.all())
    taken = {}
    for row in rows:
        key = capitalize_words(getattr(row, FIELD) or '').lower()
        taken.setdefault(key, []).append(row.pk)

    max_length = Model._meta.get_field(FIELD).max_length
    for row in rows:
        value = getattr(row, FIELD)
        if not value:
            continue
        new_value = capitalize_words(value)
        key = new_value.lower()
        if len(taken[key]) > 1:
            print(f"  [Producto] id={row.pk} no se normalizó: '{value}' "
                  f"quedaría igual a otro registro ({taken[key]}).")
            continue
        if len(new_value) > max_length:
            print(f"  [Producto] id={row.pk} no se normalizó: "
                  f"'{new_value}' supera los {max_length} caracteres.")
            continue
        if new_value != value:
            setattr(row, FIELD, new_value)
            row.save(update_fields=[FIELD])


class Migration(migrations.Migration):

    dependencies = [
        ('producto', '0002_alter_producto_cantidad_por_bulto_and_more'),
    ]

    operations = [
        migrations.RunPython(capitalize_existing, migrations.RunPython.noop),
    ]
