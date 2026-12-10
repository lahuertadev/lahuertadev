# Compras

## Objetivo
Registrar las compras que La Huerta realiza a sus proveedores: el importe total y la seña, y si se quiere el detalle de productos con cantidades y precios. Cada compra actualiza automáticamente la cuenta corriente del proveedor.

## Alcance
- Crear, editar y anular compras (una compra no se elimina: se anula y queda como registro, DEV-159).
- Cargar de una vez varias compras a distintos proveedores para una misma fecha (carga masiva).
- Listar compras con filtros por proveedor (puesto o nombre, como en Pagos de Compras), importe y rango de fechas.
- Una compra se carga **solo con el importe total** (lo que interesa es el total, no cómo se llega a él), tanto en la carga simple como en la masiva. El **detalle de productos es opcional** (DEV-158): con él, la compra tiene uno o más ítems con cantidad, precio por bulto y precio unitario, y el importe se calcula como `Σ(cantidad × precio_bulto)`.
- La deuda con el proveedor es el importe menos la seña.
- Las compras cargadas antes de este cambio conservan sus productos.
- La cuenta corriente del proveedor se ajusta automáticamente al crear, editar o anular una compra.
- El estado de pago (PENDIENTE, PARCIAL, ABONADO) y el saldo pendiente de cada compra salen de la seña más lo que le aplicaron sus pagos. Un pago puede cubrir varias compras: a cada una le cuenta solo lo que le aplicó (DEV-150, ver `pagos-compras.md`).

## Flujo de uso
1. El usuario accede a **Compras** desde el menú principal.
2. Ve el listado de compras con número, fecha, proveedor, bultos, seña e importe.
3. Hace clic en **Nueva compra** y elige el tipo de carga: **Carga simple** (un proveedor para una fecha) o **Carga masiva** (ver más abajo).
4. En la carga simple, busca el proveedor escribiendo su nombre o puesto y lo elige de la lista, e ingresa la fecha, el **importe** total de la compra y la seña (vacía si no se dejó; ya no hay interruptor "¿Se dejó seña?"). En la carga masiva cada fila tiene el mismo buscador.
5. Debajo de los datos se ve una franja con el **Total de la compra** (importe menos seña) y la **Cuenta corriente del proveedor** antes → después de la compra. Al editar una compra sin cambiar el proveedor, el saldo después suma solo la diferencia con la deuda que la compra ya tenía; si se cambia el proveedor, se ve el del proveedor nuevo con la deuda entera.
6. Opcional: al lado de la seña, **¿Cargar detalle de productos?** en Sí abre la tabla de ítems (producto, cantidad, tipo de venta y precio por bulto). El formulario calcula el subtotal por ítem y el importe pasa a ser de solo lectura, calculado con los productos. Si se vuelve a No, la compra se guarda solo con el importe.
7. Confirma. El sistema guarda la compra, actualiza la cuenta corriente del proveedor y redirige al listado.
8. Desde el listado puede editar o anular una compra existente (ver [Anular una compra](#anular-una-compra)).

## Validaciones importantes
- Debe seleccionarse un proveedor.
- La fecha es obligatoria.
- Sin detalle de productos, el importe es obligatorio y mayor a 0.
- Con detalle de productos, al menos un producto es requerido y no se puede repetir el mismo producto en una misma compra.
- El backend recibe el importe o los productos, nunca los dos: con productos el importe se calcula.
- Si el proveedor ya tiene una compra cargada en esa fecha, se muestra un aviso debajo del proveedor y otra vez al confirmar. No es bloqueante: se puede guardar igual. Al editar, la propia compra no cuenta.
- Con detalle, cantidad y precio por bulto son obligatorios por ítem.
- El precio unitario es opcional.

## Pantallas involucradas
- `/buy` — Listado de compras, con solapas **Vigentes** (al entrar), **Por pagar** (pendientes y parciales: las que tienen saldo), **Abonadas** y **Anuladas**. Las tres primeras traen solo compras vigentes. La acción de la columna Acción es **Anular**; en una compra anulada, Editar y Anular quedan grisados.
- `/buy/create` — Elección del tipo de carga (simple o masiva)
- `/buy/create/simple` — Formulario de nueva compra (un proveedor)
- `/buy/create/bulk` — Carga masiva de compras
- `/buy/edit/:id` — Formulario de edición de compra. Una compra con productos se abre con el detalle activado; una cargada solo con el total, con su importe. Si se guarda con el detalle desactivado, la compra pasa a ser solo por el total y pierde los productos que tenía. Una compra anulada no se edita: la pantalla lo avisa y ofrece volver al detalle.
- `/buy/detail/:id` — Detalle de compra: datos, importes, estado de pago, productos y **pagos** (cada pago con su fecha, tipo y lo que le aplicó a esta compra; si el pago cubre varias compras, también su importe total). Tocar un pago abre su detalle. Abajo, la sección **Cuenta corriente del proveedor** muestra cuánto la movió la compra: el alta, cada edición que cambió la deuda y la anulación, con la fecha, el importe con signo y el saldo antes y después (DEV-158); una compra cargada antes de DEV-158 no tiene movimientos y no muestra la sección. Si la compra está anulada, arriba de todo se ve la sección **Anulación** (fecha y motivo) y no hay Editar ni Anular; los pagos se siguen listando como registro. En mobile, Anular está abajo, junto a Editar y Volver.

## Endpoints involucrados
- `GET /buy/` — Listado de compras vigentes con filtros opcionales (`supplier`: puesto exacto o parte del nombre; `proveedor_id`, `fecha_desde`, `fecha_hasta`, `importe_min`, `importe_max`; `payment_status`: `por_pagar` o `abonadas`, comparando el importe con la seña más lo aplicado por los pagos vigentes, o `anuladas`, que trae solo las anuladas). Cada compra trae `estado_compra`, `fecha_anulacion`, `motivo_anulacion` y `current_payments` (los pagos vigentes que la cubren, con lo que le aplica cada uno).
- `POST /buy/` — Crear compra con `{ proveedor, fecha, senia, importe }` (solo el total) o `{ proveedor, fecha, senia, items }` (con detalle; el importe se calcula). Con los dos, o con ninguno, responde 400.
- `POST /buy/bulk/` — Crear varias compras para una misma fecha (carga masiva)
- `GET /buy/:id/` — Detalle de compra, con `payments` (`id`, `fecha_pago`, `tipo_pago`, `importe_abonado`, `importe_aplicado`) y `account_movements` (los movimientos de la cuenta corriente del proveedor que generó la compra, ver `proveedores.md`). El listado no trae los pagos ni los movimientos.
- `PUT /buy/:id/` — Actualizar compra. Con `items` se reemplaza el detalle y se recalcula el importe; con `importe` (sin `items`) la compra pasa a ser solo por el total y se le borra el detalle; sin ninguno de los dos, el importe y el detalle no cambian.
- `POST /buy/:id/cancel/` — Anular compra con `{ motivo }` (obligatorio, hasta 200 caracteres). 400 sin motivo o si ya está anulada; responde el detalle de la compra anulada. `PUT`/`PATCH` de una compra anulada devuelven 400. Ya no hay `DELETE`.

## Anular una compra
Una compra no se elimina: se anula (DEV-159), igual que los pagos. Sirve para una compra cargada por error o una operación que se cayó.

### Flujo de uso
1. En el listado, **Anular** en la columna Acción (en mobile, desde el detalle).
2. El diálogo dice el número, el proveedor y el importe de la compra, cuánto baja la deuda con el proveedor (importe menos seña) y qué pagos vigentes dejan de aplicarle cuánto.
3. Se escribe el **motivo**, obligatorio: sin motivo no se puede confirmar.
4. Al confirmar, la compra pasa a la solapa **Anuladas** con su fecha de anulación y su motivo.

### Qué pasa al anular
- **Cuenta corriente:** baja la deuda de la compra (importe menos seña).
- **Pagos vigentes que la cubren:** no se anulan, porque el pago existió (el proveedor recibió la plata o los cheques). Lo que le aplicaban a la compra queda **a cuenta**, a favor de La Huerta con el proveedor. Sus cheques no cambian.
- **Pagos anulados que la cubrían:** no se tocan; su importe ya había vuelto a la cuenta corriente.
- **Registro:** la compra conserva lo que le había aplicado cada pago, y cada pago sigue mostrando la compra, tachada y con la etiqueta "Compra anulada".

Ejemplo: una compra de $500.000 con un pago vigente de $300.000 y uno anulado de $200.000. Antes de anularla, la deuda con el proveedor era $200.000. Al anularla baja $500.000 y queda en -$300.000: los $300.000 del pago vigente quedan a cuenta, y el pago anulado queda igual.

### Después de anular
- La compra anulada no se puede editar ni volver a anular, y no aparece entre las compras pendientes al cargar o editar un pago.
- Lo que quedó a cuenta se puede aplicar a otra compra editando el pago (por ejemplo, a la compra cargada bien).
- Si la compra era de una carga masiva por error, se puede volver a cargar la del mismo proveedor y fecha: las anuladas no cuentan para el aviso de compra repetida.

## Carga masiva

### Objetivo
En el Mercado Central se compra en una misma fecha a varios proveedores (uno por puesto). La carga masiva permite registrar todas esas compras en una sola sesión, sin volver a cargar la fecha ni reiniciar el formulario por cada proveedor. El resultado es el mismo que cargarlas una por una: **una compra separada por proveedor**.

### Flujo de uso
1. En **Nueva compra** se elige **Carga masiva**.
2. Se ingresa la fecha una sola vez, arriba de todo. Todas las compras de la carga usan esa fecha.
3. Se completa la primera fila de la tabla: proveedor, **importe** total y seña (vacía si no se dejó). La fila muestra el total de la compra (importe menos seña) y la cuenta corriente del proveedor: el saldo actual → el que le queda después de esa compra.
4. Opcional: el botón de lista de la fila (**Detalle de productos**) abre debajo la tabla de productos, igual que en la carga simple. Con el detalle, el importe se calcula con los productos y queda bloqueado. Se vuelve a tocar para quitarlo.
5. Con **Agregar proveedor** se suma otra fila, y así por cada proveedor de la planilla. Abajo a la derecha, **Total de la carga** suma el total de todas las compras.
   En mobile cada compra es una tarjeta con los mismos campos, el interruptor **¿Cargar detalle de productos?** y el resumen de la carga simple (total de la compra y cuenta corriente antes → después).
6. Si el proveedor elegido ya tiene una compra en esa fecha, se avisa debajo del selector (sin bloquear).
7. Se presiona **Confirmar N compras**. Antes de guardar, el sistema muestra una advertencia agrupada por proveedor si el proveedor ya tiene una compra cargada para esa fecha. El usuario puede volver a revisar o guardar igual.
8. Si todas se guardan, vuelve al listado de compras con un aviso de éxito.
9. Si alguna falla, las que se guardaron quedan marcadas como **guardadas** (con su número de compra) y bloqueadas, y las que fallaron muestran su error. Se corrigen y se vuelve a confirmar: solo se envían las que faltan.

### Validaciones importantes
- La fecha es obligatoria y queda fija una vez que hay compras guardadas en la carga.
- Un proveedor no puede repetirse en la misma carga: al elegirlo en una fila, desaparece del selector de las demás.
- Sin detalle de productos, el importe de cada compra es obligatorio y mayor a 0.
- Un mismo producto puede cargarse para distintos proveedores, pero no dos veces para el mismo (igual que en la carga simple).
- Cada compra se valida y guarda de forma independiente: un error en una no impide guardar las otras.

### Endpoint
`POST /buy/bulk/` recibe `{ fecha, compras: [{ proveedor, senia, importe }] }` (con el detalle, cada compra lleva `items` en lugar de `importe`, con las mismas reglas que `POST /buy/`) y responde `{ creadas: [{ index, compra }], errores: [{ index, errores }] }`, donde `index` es la posición de la compra en la lista enviada.
- `201` — se guardaron todas.
- `207` — se guardaron algunas.
- `400` — no se guardó ninguna, o la carga es inválida (sin fecha, sin compras o con un proveedor repetido).

## Vacíos
Los vacíos **no se cargan en la compra**. Como el proveedor a veces los incluye en la misma factura y a veces los informa aparte (o más tarde), se registran en una pantalla propia: **Proveedores → Vacíos**. Ver [vacios.md](vacios.md).

Los formularios de compra (carga simple y masiva) muestran un aviso fijo recordándolo.

## Consideraciones
- La cuenta corriente del proveedor (`cuenta_corriente`) se actualiza automáticamente en el backend con cada operación de compra, y cada cambio queda registrado como movimiento (DEV-158): **Compra** (importe menos seña; si la seña cubre todo, no hay movimiento), **Edición de compra** (la diferencia de deuda; si no cambió, no hay movimiento) y **Anulación de compra**.
- Al editar una compra y cambiar el proveedor, el sistema ajusta el balance de ambos proveedores: registra una edición en cada uno (al anterior le saca la deuda y al nuevo se la suma).
- Al anular una compra, su deuda neta (importe menos seña) se revierte en la cuenta corriente del proveedor. Antes (DEV-150) una compra que cubría algún pago no se podía eliminar; DEV-159 reemplaza ese bloqueo por la anulación.
- Una compra anulada no tiene saldo pendiente. En el listado su estado se ve como "Anulada".
- Un pago anulado deja de contar para lo pagado y el estado de la compra; el detalle lo sigue listando, tachado y con la etiqueta "Anulado".
- El precio unitario no afecta el cálculo del importe total; es un dato informativo para la gestión de precios de venta.
- El tutorial de Compras tiene dos caminos: en **Nueva compra** se elige la carga simple o la masiva y sigue por la elegida. Cada camino carga la compra con el importe; el paso **Detalle de productos** solo lo muestra, sin activarlo. Como hay pasos en las dos pantallas, el birrete también aparece adentro de la carga simple y de la masiva, para empezar o retomar el tutorial desde ahí.
- Los vacíos **no forman parte de la compra** ni de su importe: impactan en la cuenta corriente del proveedor a través de sus propios movimientos (ver [vacios.md](vacios.md)).
