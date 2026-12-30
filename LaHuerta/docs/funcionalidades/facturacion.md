# Facturación

## Objetivo
Gestionar la emisión de comprobantes comerciales: Remitos, Facturas electrónicas (A/B/C/M), Notas de Débito (A/B/C/M) y Notas de Crédito (A/B/C/M) con integración a ARCA/AFIP mediante el servicio WSFEv1.

## Alcance
- Creación, edición y eliminación de Remitos
- Creación de Facturas electrónicas con CAE (ARCA/AFIP)
- Facturación del remito del día: la factura se hace a partir del remito y lo reemplaza en la cuenta corriente
- Creación de Notas de Débito electrónicas asociadas a una Factura original
- Creación de Notas de Crédito electrónicas asociadas a una Factura original
- Actualización automática de la cuenta corriente del cliente
- Vista de impresión para Facturas/ND/NC (con QR AFIP) y para Remitos
- Impresión por copias: Facturas/ND/NC en Original, Duplicado y Triplicado; Remitos en Original y Duplicado. Cada copia repite todas las hojas del comprobante con su leyenda
- Listado con tabs separadas (Facturas / Remitos) y filtros
- Facturación con precio manual para clientes sin lista de precios

## Tipos de comprobante

| Tipo | Abreviatura | codigo_afip | Electrónico |
|---|---|---|---|
| Factura A | A | 1 | Sí |
| Factura B | B | 6 | Sí |
| Factura C | C | 11 | Sí |
| Factura M | M | 51 | Sí |
| Nota de Débito A | NDA | 2 | Sí |
| Nota de Débito B | NDB | 7 | Sí |
| Nota de Débito C | NDC | 12 | Sí |
| Nota de Débito M | NDM | 52 | Sí |
| Nota de Crédito A | NCA | 3 | Sí |
| Nota de Crédito B | NCB | 8 | Sí |
| Nota de Crédito C | NCC | 13 | Sí |
| Nota de Crédito M | NCM | 53 | Sí |
| Remito | R | null | No |

La regla para la selección automática del tipo de factura según la condición IVA del cliente:
- Responsable Inscripto (codigo_afip=1) y Monotributo (codigo_afip=6) → Factura A
- Exento, Consumidor Final, No Responsable, No Categorizado → Factura B

## Flujo de uso — Remito

1. Ir a Facturas → Nueva
2. Seleccionar cliente → el tipo se precarga automáticamente (Factura A o B según condición IVA)
3. Cambiar el tipo a Remito si se desea
4. Ingresar fecha e ítems (producto, cantidad, tipo de venta)
5. El precio se resuelve automáticamente desde la lista de precios del cliente (o se ingresa a mano si el cliente no tiene lista, ver [Clientes sin lista de precios](#clientes-sin-lista-de-precios))
6. Confirmar → se asigna número de comprobante secuencial por tipo, sin contactar AFIP
7. `subtotal = total` (sin IVA para remitos)
8. La cuenta corriente del cliente aumenta en el valor del `total`

Se puede editar (fecha, cliente, productos) y eliminar siempre que no tenga pagos imputados y no se haya facturado (ver [Factura a partir del remito del día](#factura-a-partir-del-remito-del-día)).

Al editar, el **tipo de comprobante no se puede cambiar** (el selector queda fijo y el backend responde 400 si llega otro tipo). Antes se podía pasar un remito a Factura A desde Editar: quedaba en la solapa Facturas sin CAE y sin existir en ARCA, editable y con el detalle mostrando el remito. Para facturar un remito se usa Nueva factura eligiéndolo en "Remito a facturar".

## Flujo de uso — Factura electrónica (ARCA/AFIP)

1. Ir a Facturas → Nueva
2. Seleccionar cliente → el tipo de factura se precarga automáticamente según su condición IVA
3. Ingresar fecha e ítems con su alícuota de IVA por producto (default 10,5%, editable: 0%, 2,5%, 5%, 10,5%, 21%, 27%)
4. El precio se resuelve desde la lista de precios del cliente (o se ingresa a mano si el cliente no tiene lista, ver [Clientes sin lista de precios](#clientes-sin-lista-de-precios))
5. Confirmar → el sistema:
   - Calcula `subtotal` (suma de `cantidad × precio` sin IVA)
   - Calcula `total` (suma de `cantidad × precio × (1 + iva_rate/100)` por ítem)
   - Se autentica con WSAA (con caché de token para evitar re-autenticaciones)
   - Emite el comprobante en WSFEv1 con `AgregarIva` por cada tasa distinta
   - Obtiene CAE, número de comprobante y fecha de vencimiento del CAE
6. La cuenta corriente del cliente aumenta en el valor del `total` (con IVA)

Una vez emitida (con CAE) la factura **no puede editarse ni eliminarse**.

## Factura a partir del remito del día

A primera hora todos los clientes salen con su remito. Al mediodía, ya con las devoluciones y faltantes, a los clientes en blanco se les hace la factura de ARCA; a los que van solo con remito les queda el remito de la mañana (que se edita si algo no se entregó o se devolvió).

1. Ir a Facturas → Nueva y elegir el cliente. El tipo queda en Factura A/B/C/M.
2. En **Remito a facturar** elegir el remito del cliente. La lista muestra solo sus remitos sin facturar; el campo es opcional ("Sin remito" para una factura suelta).
3. Se cargan los productos del remito. Si el cliente tiene lista de precios, el precio sale de la lista; si no, se toma el del remito. Se corrigen cantidades, se sacan o se suman productos antes de confirmar.
4. Confirmar → la factura se emite en ARCA como cualquier otra. El remito no se informa a ARCA ni aparece en la factura impresa.
5. **Cuenta corriente:** la factura reemplaza al remito. Se resta el total del remito y se suma el de la factura (con IVA), así la deuda no se cuenta dos veces.

Reglas:
- Un remito se factura una sola vez, con una sola factura (hay un remito por cliente por día).
- El remito tiene que ser del mismo cliente que la factura.
- Un remito facturado ya no se puede editar ni eliminar. Mientras no tenga factura, se edita y se elimina como siempre.
- No se contemplan pagos imputados al remito antes de facturarlo.
- El reporte del cliente no cuenta los remitos ya facturados: cuenta su factura.
- El vínculo usa el mismo campo `factura_asociada` que las ND/NC. Desde el remito, sus comprobantes vinculados se leen con `comprobantes_asociados`, y la respuesta de la API trae `facturado`.

## Flujo de uso — Nota de Débito

1. Ir a Facturas → Nueva
2. Seleccionar cliente y tipo Nota de Débito A/B/C/M
3. Seleccionar la factura original asociada (solo facturas del mismo tipo y con CAE)
4. Elegir cómo cargar los productos:
   - **Cargar todos**: pre-popula los ítems de la factura original con precios editables
   - **Individualmente**: tabla vacía, el usuario ingresa productos y precios manualmente
5. Los precios siempre son manuales para ND (no se consulta la lista de precios)
6. Confirmar → el sistema valida la compatibilidad de tipos y emite la ND en AFIP con referencia al comprobante original (`CbtesAsoc`)
7. La cuenta corriente del cliente aumenta en el `total` de la ND — **la ND no reemplaza ni anula la factura original**, ambas coexisten

## Flujo de uso — Nota de Crédito

1. Ir a Facturas → Nueva
2. Seleccionar cliente y tipo Nota de Crédito A/B/C/M
3. Seleccionar la factura original asociada (solo facturas del mismo tipo base y con CAE)
4. Elegir cómo cargar los productos:
   - **Cargar todos**: pre-popula los ítems de la factura original con precios editables
   - **Individualmente**: tabla vacía, el usuario ingresa productos y precios manualmente
5. Los precios siempre son manuales para NC (no se consulta la lista de precios)
6. Confirmar → el sistema valida la compatibilidad de tipos y emite la NC en AFIP con referencia al comprobante original (`CbtesAsoc`)
7. La cuenta corriente del cliente **disminuye** en el `total` de la NC

La NC puede acreditar parcialmente (un ítem, una diferencia de precio) o totalmente (mismo importe que la factura original). El sistema no valida si el importe de la NC supera el de la factura original — es responsabilidad del operador.

## Clientes sin lista de precios

A algunos clientes no se les factura con lista: el precio se pone a mano en cada comprobante.

**Configuración en el cliente:** en el alta y la edición del cliente, la sección *Datos de Facturación* tiene el interruptor **"¿Se le factura con lista de precios?"**:
- **Sí**: se muestra el selector de lista, que es obligatorio.
- **No**: el selector se oculta y el cliente se guarda sin lista.

No hay un campo aparte: "se factura con lista" se deduce de si el cliente tiene `lista_precios` asignada. Al editar, el interruptor refleja ese estado. El detalle del cliente muestra el nombre de la lista o **"Precio manual"**.

**Al facturar:**
1. Se elige el cliente sin lista: el flujo es el mismo que con lista, pero los precios no se precargan.
2. El precio de cada renglón se ingresa a mano y es obligatorio: sin precio no deja confirmar.
3. Cada renglón guarda el precio usado (`precio_aplicado`), igual que con lista.
4. Si se cambia a un cliente con el otro modo de precio (con lista ↔ sin lista), los renglones cargados se vacían.

La edición de un remito sigue el mismo criterio: con lista se recalcula desde la lista, sin lista se usan los precios ingresados. Las Notas de Débito y Crédito siguen siempre con precio manual, tenga o no lista el cliente.

## Validaciones importantes

**Factura a partir de un remito:**
- `factura_asociada` tiene que ser un remito (comprobante sin `codigo_afip`), del mismo cliente y sin facturar
- Un remito no puede tener comprobante asociado
- Un remito facturado no se puede editar ni eliminar (409)
- El tipo de comprobante no se puede cambiar al editar (400)

**Remito y Factura electrónica:**
- Si el cliente tiene lista, todos los productos deben tener precio en esa lista (el precio enviado desde el formulario se ignora)
- Si el cliente no tiene lista, todos los ítems deben tener precio ingresado manualmente

**Factura electrónica:**
- El tipo de factura debe ser compatible con la condición IVA del cliente (Factura A solo para Responsable Inscripto)
- No se puede editar ni eliminar una vez emitida por AFIP

**Nota de Débito:**
- Debe referenciar una factura original con CAE
- El tipo debe ser compatible: ND A → Factura A, ND B → Factura B, etc.
- No se puede hacer una ND sobre otra ND
- Todos los ítems deben tener precio ingresado manualmente
- No se puede eliminar la factura original si tiene NDs asociadas (PROTECT)

**Nota de Crédito:**
- Debe referenciar una factura original con CAE
- El tipo debe ser compatible: NC A → Factura A, NC B → Factura B, etc.
- Todos los ítems deben tener precio ingresado manualmente
- No se puede eliminar la factura original si tiene NCs asociadas (PROTECT)

## Cuenta corriente del cliente

La cuenta corriente se actualiza automáticamente:
- **Creación**: aumenta en `total`
- **Factura a partir de un remito**: aumenta en `total` de la factura y disminuye en el `total` del remito
- **Edición de remito**: ajusta por la diferencia (`nuevo_total - viejo_total`)
- **Cambio de cliente en remito**: descuenta del cliente anterior, suma al nuevo
- **Eliminación de remito**: disminuye en `total`

Para facturas electrónicas y NDs: no se puede modificar ni eliminar (con CAE), por lo tanto la cuenta corriente solo puede aumentar.
Para NCs: la cuenta corriente **disminuye** en el `total` de la NC al momento de la creación. No se puede modificar ni eliminar una NC emitida.

## Cálculo de importes

```
subtotal = Σ (cantidad × precio_aplicado)   # sin IVA
total    = Σ (cantidad × precio_aplicado × (1 + iva_rate/100))  # con IVA por ítem
```

Para remitos: `subtotal == total` (sin IVA).

### Redondeo del precio unitario

En facturas y remitos, el `precio_aplicado` de cada renglón se redondea **para arriba a la centena** antes de calcular los importes: $ 2.678,88 pasa a $ 2.700, $ 744 a $ 800, y $ 2.700 queda igual. Es el mismo criterio que usa la lista de precios para el precio sugerido por unidad.

- Vale para el precio de la lista y para el cargado a mano (clientes sin lista), en el alta, en la edición de un remito y en la factura a partir del remito.
- El backend redondea siempre (`BillService._round_unit_price`, paso `PRICE_ROUNDING_STEP` en `factura/constants.py`), así que el precio guardado y el impreso son el redondeado.
- El formulario muestra el precio de la lista ya redondeado, y el precio a mano se redondea al salir del campo, para que el total que se ve sea el que se guarda.
- Las Notas de Débito y Crédito **no** se redondean: corrigen importes exactos.
- Los comprobantes ya emitidos no cambian.

## Pantallas involucradas

- `/bill` — Listado con tabs Facturas / Remitos, filtros y badges por tipo
  - En la columna Acción, junto a la lupa, Descargar (flecha) abre el mismo "Imprimir / Guardar PDF" de la vista del comprobante sin salir del listado, tanto para facturas como para remitos. Carga la vista de impresión en un iframe oculto con `?print=1` (`utils/billDownload.js`, `hooks/useAutoPrint.js`), así el PDF es idéntico al del detalle. Mientras se prepara, el botón queda grisado; si el comprobante no carga, avisa con un error. En mobile no hay columna de acciones: se descarga desde el detalle.
  - El PDF se propone con el nombre "<tipo> <cliente> <dd-mm-aa>" (ej. "Remito Kona 30-12-26", "Factura A Kona 30-12-26"), tanto al descargar desde el listado como con "Imprimir / Guardar PDF" en la vista del comprobante: es el título de la pestaña mientras se imprime.
- `/bill/create` — Formulario de creación
- `/bill/edit/:id` — Formulario de edición (solo remitos sin pagos)
- `/bill/detail/:id` — Vista de detalle
- `/bill/print/:id` — Impresión de remito
- `/bill/invoice/:id` — Impresión de factura/ND con QR AFIP

## Integración ARCA/AFIP

- **Autenticación**: WSAA con caché de token en archivo JSON. Se renueva automáticamente al vencer.
- **Emisión**: WSFEv1 (`CompUltimoAutorizado` + `CrearFactura` + `AgregarIva` + `CAESolicitar`)
- **Ambientes**: homologación (`homologacion=True`) para desarrollo, producción para deployment real
- **Consumidor Final**: usa `tipo_doc=99` y `nro_doc=0` (sin identificación fiscal)

## Consideraciones

- El `numero_comprobante` para facturas electrónicas lo asigna AFIP, no el sistema
- El `numero_comprobante` para remitos lo asigna el sistema en forma secuencial por tipo
- El IVA de cada ítem se guarda en `factura_producto.iva_rate` con default 10,5%
- La vista de impresión de facturas muestra QR de AFIP — solo funciona correctamente en producción (los comprobantes de homologación no existen en el portal de AFIP)
- Pendiente: imputación de pagos de clientes a facturas específicas (backend implementado, frontend sin pantalla)
