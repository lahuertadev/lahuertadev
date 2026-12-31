# Auditoría de operaciones

## Objetivo
Saber qué usuario cargó, modificó, anuló o borró cada registro con impacto en dinero o estado, cuándo lo hizo y qué cambió. Ver DEV-156.

## Alcance
- Cada alta, modificación y baja de las tablas auditadas guarda una versión del registro con el usuario, la fecha y hora, y el tipo de cambio.
- Por la API se consulta el listado general de cambios de todas las secciones, con filtros, y el detalle de un registro: quién lo registró, quién lo modificó por última vez, quién lo anuló y la lista de sus cambios, con el valor anterior y el nuevo de cada campo.
- Solo lo consulta el socio (rol `superuser`). Al administrador y al empleado la API les responde 403.
- Lo cargado antes de DEV-156 no tiene historial de quién lo cargó: se muestra como "Sin registro". Al aplicar la auditoría, la migración `auditoria/0001_estado_inicial` guarda una **versión inicial** de cada registro que ya existía (sin usuario, con el motivo "Estado al iniciar la auditoría"). No se lista como un cambio: es la base para que el primer cambio real muestre qué valores cambió (ej. Estado: En cartera → Depositado).
- Un registro que cambió antes de esa migración (solo pasa en desarrollo) no tiene versión inicial: su primer cambio se lista sin campos y con `first_recorded: true`, y la pantalla explica por qué.
- Los estados que se guardan como código (el estado del cheque) se muestran con el texto de sus pantallas (`VALUE_LABELS` en `auditoria/constants.py`).
- Lo que hace el sistema sin un usuario (migraciones, comandos de consola) queda sin usuario.
- No incluye los catálogos (bancos, tipos de pago, mercados, etc.), los productos ni las listas de precios.

## Flujo de uso
1. El socio entra a **Auditoría** desde el menú (solo lo ve el rol `superuser`).
2. Ve los cambios de todas las secciones, del más nuevo al más viejo: fecha y hora, usuario, sección, registro y tipo (Alta en verde, Modificación en ámbar, Anulación y Baja en rojo).
3. Con **Filtros** acota por rango de fechas, usuario, sección o tipo.
4. Al tocar un cambio (o el ícono de detalle) se abre su detalle: quién, cuándo, la sección y el registro, y **Qué cambió**, cada campo con el valor anterior tachado y el nuevo. Abajo, **Otros cambios del registro** lleva al detalle de cada uno.
5. **Ver registro** abre la pantalla de detalle del registro (no aparece si el registro se borró).

## Pantallas involucradas
- **Auditoría** (`/audit`): listado con `GenericList` y filtros (`pages/auditoria/list`).
- **Detalle de un cambio** (`/audit/detail/<entidad>/<registro>/<cambio>`): `pages/auditoria/detail/AuditChangeDetail.jsx`. Los datos salen del detalle del registro; un guardado sin cambios no está en él, así que se muestra con la fila del listado que llega en el state de la navegación.

## Cómo funciona
Se usa `django-simple-history`. Cada modelo auditado declara `history = HistoricalRecords(table_name='<tabla>_historial')`, y la librería crea una tabla `<tabla>_historial` con:

| Columna | Qué guarda |
|---|---|
| `history_id` | Id de la versión. |
| `id` y las demás columnas | Copia del registro tal como quedó en ese cambio. Las FKs guardan el id, sin constraint, para que el historial sobreviva a un borrado. |
| `history_date` | Fecha y hora del cambio, del servidor. |
| `history_type` | `+` alta, `~` modificación, `-` baja. |
| `history_user_id` | El usuario que hizo el cambio (FK a `usuario`, `SET_NULL`). |
| `history_change_reason` | Motivo opcional del cambio. |

El usuario sale de la sesión: `simple_history.middleware.HistoryRequestMiddleware`, después de `AuthenticationMiddleware` en `settings.py`, lo toma del request de cada guardado.

Una anulación es una modificación: el registro anulado es la versión en la que el campo de estado pasa a anulado.

## Tablas auditadas
- **Con consulta por la API:** `pago_cliente`, `pago_compra`, `cheque`, `cheque_propio`, `factura`, `compra`, `gasto`, `movimiento_vacio`, `cliente` y `proveedor`.
- **Solo historial, sin consulta propia todavía:** `imputacion_pago`, `pago_compra_cheque`, `pago_compra_cheque_propio`, `pago_factura`, `compra_producto`, `factura_producto`, `movimiento_vacio_contenedor`, `direccion` y `movimiento_cuenta_corriente_proveedor`.

La cuenta corriente de clientes y proveedores es un campo de su tabla: cada operación que la mueve deja una versión del cliente o del proveedor, con el usuario de esa operación.

## Endpoints
Los dos son solo para el socio (`IsSuperuser`).

### Listado general
`GET /api/audit/`: los cambios de todas las secciones, del más nuevo al más viejo, hasta 500 (`AUDIT_LIST_LIMIT`; el proyecto no pagina, así que se acota con los filtros).

| Filtro | Valor |
|---|---|
| `fecha_desde`, `fecha_hasta` | Fecha (`AAAA-MM-DD`), los dos días incluidos. |
| `usuario` | Id del usuario que hizo el cambio. |
| `seccion` | Clave de la entidad (ver abajo). |
| `tipo` | `created` (alta), `updated` (modificación), `cancelled` (anulación) o `deleted` (baja). |

```json
[
  {
    "id": "buy-108",
    "change_id": 108,
    "date": "2026-12-17T18:42:00-03:00",
    "user": "Pablo Antúnez",
    "entity": "buy",
    "entity_label": "Compras",
    "record_id": 1048,
    "record_label": "Compra N.º 1048 del 16/12/2026",
    "type": "cancelled",
    "type_label": "Anulación"
  }
]
```

- La **anulación** es la modificación en la que el campo de estado pasa a anulado y la versión anterior no lo estaba. Un guardado posterior, con el registro todavía anulado, es una modificación. El filtro `updated` deja afuera las anulaciones.
- El **nombre del registro** (`record_label`) se arma con los campos de la propia versión (`record_label` en `AUDITED_ENTITIES`), sin consultar relaciones, así que también sirve para un registro borrado.
  - Las facturas son la excepción (`record_label_builder: 'bill'`): se nombran por su tipo y su número de comprobante, como en el listado de Facturación, no por el id interno. Una factura o nota emitida en ARCA va con su número completo ("Factura A00000003 del 31/12/2026", "Nota de Crédito NCB00000001 del …"), y un remito o cualquier comprobante que no se emite en ARCA, con su número propio ("Remito N.º 15 del 29/12/2026"). El tipo sale del catálogo `tipo_factura`, que se lee una sola vez por consulta. En mobile se ve el mismo nombre, cortado si no entra.
- A diferencia del detalle, el listado muestra cada guardado, aunque no haya cambiado ningún campo: comparar cada versión con la anterior en todo el listado sería una consulta por fila.
- Los campos que cambiaron se piden al abrir un cambio, con el detalle del registro (`/api/audit/<entity>/<record_id>/`), buscando el cambio por su `change_id`.
- Devuelve 400 si un filtro no es válido o si `fecha_hasta` es anterior a `fecha_desde`.

### Detalle de un registro
`GET /api/audit/<entidad>/<id>/`. Además del resumen y los cambios, trae la sección (`entity_label`) y el nombre del registro como está ahora (`record_label`, `null` si no tiene historial)., con la entidad igual que la URL de su pantalla: `client-payment`, `purchase-payment`, `checks`, `own-checks`, `bill`, `buy`, `expense`, `empty-movement`, `client`, `supplier`.

```json
{
  "created_by": "Pablo Antúnez",
  "created_at": "2026-12-01T09:14:00-03:00",
  "updated_by": "Marta Gómez",
  "updated_at": "2026-12-03T16:40:00-03:00",
  "cancelled_by": null,
  "cancelled_at": null,
  "changes": [
    {
      "id": 108,
      "date": "2026-12-03T16:40:00-03:00",
      "user": "Marta Gómez",
      "type": "updated",
      "type_label": "Modificación",
      "reason": null,
      "fields": [
        {"field": "importe_abonado", "label": "Importe abonado", "old": "120000.00", "new": "150000.00"}
      ]
    }
  ]
}
```

- Los cambios van del más nuevo al más viejo.
- Un guardado que no cambió nada no se lista ni cuenta como modificación.
- Los valores se muestran como los ve el usuario: la etiqueta de una opción ("Anulado"), Sí/No, el texto del registro relacionado ("Efectivo"). Si el registro relacionado se borró: "Registro borrado (id X)".
- El usuario es el nombre y apellido, o el nombre de usuario si no los tiene.
- Devuelve 404 si la entidad no está auditada, o si el registro no existe y no tiene historial. Un registro borrado que tiene historial sí se puede consultar.

## Consideraciones
- **Operaciones en bloque:** `bulk_create`, `bulk_update` y `QuerySet.update()` no guardan historial. En las tablas auditadas se usan `bulk_create_with_history` y `bulk_update_with_history` de `simple_history.utils` (ej. las imputaciones de un pago y la asignación de una lista de precios a varios clientes).
- **Entidad nueva:** si tiene impacto en dinero o estado, declara `history` y, si se consulta por pantalla, se suma a `AUDITED_ENTITIES` en `auditoria/constants.py`, con su sección (`label`), el nombre del registro (`record_label`) y su campo y valor de anulado, si se anula.
- **Volumen:** cada guardado agrega una fila al historial. El listado general hace una consulta por sección (10 en total) y la anulación sale de una subconsulta, sin una consulta por fila.
