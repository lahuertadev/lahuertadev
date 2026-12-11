# Solapas Activos / Inactivos del listado (parámetro state): el campo estado del cliente es un booleano.
class ClientState:
    ACTIVE = 'ACTIVO'
    INACTIVE = 'INACTIVO'
    CHOICES = [ACTIVE, INACTIVE]


# Largos de los campos de Direccion.
STREET_MAX_LENGTH = 150
STREET_NUMBER_MAX_LENGTH = 10
FLOOR_MAX_LENGTH = 60
PLACE_NAME_MAX_LENGTH = 100
POSTAL_CODE_MAX_LENGTH = 10
FORMATTED_ADDRESS_MAX_LENGTH = 255
PLACE_ID_MAX_LENGTH = 255
COORDINATE_MAX_DIGITS = 9
COORDINATE_DECIMAL_PLACES = 6

# Partes opcionales de la dirección: vacías se guardan en NULL.
OPTIONAL_ADDRESS_FIELDS = ('numero', 'piso_depto', 'partido', 'codigo_postal', 'place_id')

# Campos del cliente que apuntan a una Direccion: facturación y entrega.
ADDRESS_FIELDS = ('direccion', 'direccion_entrega')
