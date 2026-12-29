from .text import capitalize_words, capitalize_address
from .exceptions import SystemEntityException


class SystemProtectedMixin:
    def _check_system_protected(self, instance):
        if instance.is_system:
            raise SystemEntityException('Este registro es de sistema y no puede ser modificado ni eliminado.')


class CapitalizedFieldsMixin:
    '''
    Para serializers: normaliza con capitalize_words los campos de texto listados en
    capitalized_fields antes de validarlos (así las validaciones de duplicados comparan
    contra el valor ya normalizado). Se usa en nombres, razones sociales y domicilios, y en
    la descripción de los catálogos, que es su nombre (productos, bancos, categorías, tipos
    de gasto, de unidad y de contenedor, condiciones de IVA) y de los contactos, que suele
    ser un nombre o un sector. Los textos libres (observaciones, motivos, la descripción de
    una lista de precios) y las abreviaturas ("kg") quedan como se escriben.
    Los campos de address_fields (domicilios) se normalizan con capitalize_address, que además
    escribe sus abreviaturas de una sola forma ("av" -> "Av."). También el nombre de los
    mercados, que es un lugar ("3 de Febrero").
    '''
    capitalized_fields = ()
    address_fields = ()

    def to_internal_value(self, data):
        if hasattr(data, 'copy'):
            data = data.copy()
            for fields, normalize in ((self.capitalized_fields, capitalize_words), (self.address_fields, capitalize_address)):
                for field in fields:
                    value = data.get(field)
                    if isinstance(value, str):
                        data[field] = normalize(value)
        return super().to_internal_value(data)
