# Backend architecture

Aplicar esta regla al trabajar sobre archivos backend Python/Django/DRF.

## Principios
- Respetar la arquitectura existente de La Huerta.
- Priorizar consistencia con apps reales del proyecto, especialmente las que siguen el patrón de `factura`.
- No introducir capas nuevas que el proyecto no usa.

## Idioma del código
- Variables, funciones, clases y nombres de archivos: **inglés**.
- Mensajes de error y texto visible al usuario: **español**.
- Nombres de entidades de dominio ya definidos en español (ej. `Cheque`, `PagoCliente`) se mantienen tal cual.
- Nunca usar nombres de variables en español para entidades genéricas: usar `check`, `payment`, `supplier`, etc.

## Capas del backend
Cuando aplique, seguir esta separación:
- `models.py`: entidades del dominio
- `serializers.py`: validación de entrada y serialización de salida
- `interfaces.py`: contratos abstractos
- `repositories.py`: acceso a datos y consultas ORM
- `service.py`: lógica de negocio
- `factory.py`: armado de dependencias
- `exceptions.py`: errores de dominio
- `views.py`: capa HTTP
- `urls.py`: rutas
- `tests/`: tests por capa

## Apps y modelos relacionados
Una app representa una **funcionalidad**, no una tabla (convención de Django). Una app puede tener varios modelos en su `models.py`.

- Una tabla intermedia o un modelo secundario va en la app de la funcionalidad a la que pertenece. Ej.: `NovedadUsuario` (tabla `novedad_usuario`) vive en la app `novedad`; `MovimientoVacioContenedor` en `movimiento_vacio`.
- Crear una app aparte solo si el modelo tiene vida propia: endpoints, reglas de negocio o pantallas propias.
- Las apps existentes separadas por tabla (`factura_producto`, `lista_precios_producto`, `compra_producto`, `cliente_dia_entrega`) se dejan como están: no moverlas, porque pasar un modelo de una app a otra con datos en producción es riesgoso y no aporta nada funcional. No tomarlas como patrón para casos nuevos.

## Constantes
Toda constante de una app (valores fijos, mapeos, listas de opciones, `TextChoices` compartidos) va en `constants.py` dentro de esa app, nunca suelta en `models.py`, `service.py`, `views.py` u otro archivo. Así queda un único lugar donde mirar los valores configurables. Ejemplos: `factura/constants.py`, `reporte/constants.py`, `novedad/constants.py`.

- Los demás archivos de la app la importan desde ahí (`from .constants import DEFAULT_VALIDITY_DAYS`).
- Excepción: las migraciones **no** importan constantes de la app. Una migración es una foto del momento en que se aplicó; si importara la constante y esta cambiara, la misma migración cargaría otros datos en una base nueva. En migraciones, el valor va escrito literal.

## Auditoría (quién y cuándo)
Convención definida en DEV-156. Detalle en `docs/funcionalidades/auditoria.md`.
- Todo modelo con impacto en dinero o estado (pagos, cheques, compras, facturas, gastos, cuentas corrientes y sus tablas de detalle) declara `history = HistoricalRecords(table_name='<tabla>_historial')` de `django-simple-history`. Los catálogos no.
- No agregar columnas `creado_por` / `modificado_por`: el usuario, la fecha y el tipo de cambio salen del historial.
- El usuario lo toma el middleware de la sesión: no se pasa desde la view al service.
- En un modelo auditado no usar `bulk_create`, `bulk_update` ni `QuerySet.update()`, que no guardan historial: usar `bulk_create_with_history` / `bulk_update_with_history` de `simple_history.utils`.
- Si la entidad se consulta por pantalla, sumarla a `AUDITED_ENTITIES` en `auditoria/constants.py`, con su sección (`label`), el nombre del registro (`record_label`) y, si se anula, su campo y valor de anulado. En el frontend, a `AUDIT_SECTIONS` de `constants/audit.js`.
- Un modelo que empieza a auditarse con datos ya cargados necesita su versión inicial (como `auditoria/0001_estado_inicial`): una migración de datos nueva que la cree para ese modelo, con el motivo "Estado al iniciar la auditoría". Sin ella, el primer cambio de cada registro no muestra qué valores cambió.

## Views
- Deben ser delgadas.
- Deben coordinar request, serializer, repository/service y response.
- No deben contener lógica de negocio compleja.
- No declarar `permission_classes = [IsAuthenticated]` en una view: `REST_FRAMEWORK.DEFAULT_PERMISSION_CLASSES` en `settings.py` ya lo aplica a toda la API por default. Declarar `permission_classes` solo cuando una view necesita algo **distinto** del default (ej. `AllowAny` en endpoints públicos, `IsSuperuser` en gestión de usuarios) — repetir el default es código duplicado (DRY).

## Cuándo usar service
No todo endpoint debe pasar por `service.py`.

Para endpoints simples, como:
- list
- retrieve
- gets simples
- consultas sin lógica de negocio relevante

puede usarse `view + repository` directamente.

Usar `service.py` cuando:
- haya lógica de negocio
- intervengan varias entidades
- haya cálculos
- haya reglas de dominio
- haya transacciones
- haya efectos sobre otras entidades

## Serializers
- Usarlos para validación de entrada y serialización.
- Separar por responsabilidad cuando haga falta:
  - creación
  - edición
  - respuesta
  - query params

## Repositories
- Centralizar acceso a datos.
- Encapsular queries ORM.
- Usar `select_related` y `prefetch_related` cuando corresponda.
- No duplicar queries en otras capas.

## Services
- Concentrar reglas de dominio.
- Orquestar repositories.
- Usar `transaction.atomic` cuando la operación afecte consistencia entre varias acciones.

## Exceptions
- Usar errores de dominio claros.
- Evitar mensajes ambiguos.

## Patrón 404 en views
Cuando una entidad no se encuentra, usar la excepción de dominio correspondiente (ej. `SupplierNotFoundException`).
La excepción debe lanzarse **dentro** del bloque `try` para que sea capturada por el `except`.
No retornar `Response` 404 directamente sin pasar por la excepción.

Patrón correcto:
```python
try:
    entity = self.repository.get_by_id(pk)
    if not entity:
        raise EntityNotFoundException('Entidad no encontrada.')
    # resto de la lógica
except EntityNotFoundException as e:
    return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)
```

Patrón incorrecto (raise fuera del try — la excepción no es capturada):
```python
entity = self.repository.get_by_id(pk)
if not entity:
    raise EntityNotFoundException(...)  # nunca llega al except

try:
    ...
except EntityNotFoundException as e:
    ...  # no se ejecuta
```

## Patrón de filtros en repositorios
Pasar los filtros como parámetros nombrados individuales, con valor default `None`.
Actualizar la firma en `interfaces.py` cada vez que se agregue un filtro nuevo al repositorio.

```python
# interfaces.py
def get_all_suppliers(self, searchQuery=None, mercado=None): pass

# repositories.py
def get_all_suppliers(self, searchQuery=None, mercado=None):
    queryset = Model.objects.all()
    if searchQuery:
        queryset = queryset.filter(...)
    if mercado:
        queryset = queryset.filter(...)
    return queryset
```