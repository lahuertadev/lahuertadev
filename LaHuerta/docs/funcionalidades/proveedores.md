# Proveedores

## Objetivo
Administrar los proveedores a los que La Huerta les compra: sus datos, dónde está su puesto, sus contactos y su cuenta corriente.

## Alcance
- Incluye: listado, alta, edición, detalle y eliminación de proveedores (`/supplier`).
- No incluye: las compras, los pagos ni los movimientos de vacíos del proveedor, que se cargan en sus propias pantallas (ver `compras.md`, `pagos-compras.md` y `vacios.md`). Los contactos se cargan desde el formulario del proveedor (ver `contactos.md`).

## Flujo de uso
1. Entrar a **Proveedores**. El listado se puede filtrar por nombre o nombre de fantasía y por mercado.
2. Para agregar uno, tocar **Nuevo**, completar nombre, nombre de fantasía, mercado, puesto, nave (opcional), contactos y, si hace falta, la cuenta corriente inicial (por defecto 0). Guardar.
3. Para verlo, entrar al detalle: datos, ubicación (mercado, puesto y nave), contactos y cuenta corriente.
4. Para editarlo, tocar **Editar** desde el listado o el detalle.
5. Para eliminarlo, tocar **Eliminar** desde el listado o el detalle y confirmar.

## Movimientos de la cuenta corriente
Desde DEV-158, cada operación que sube o baja la cuenta corriente de un proveedor queda registrada como un movimiento, con la fecha, el tipo, el importe (positivo sube lo que se le debe, negativo lo baja) y el saldo antes y después. La cuenta corriente del proveedor es siempre el saldo posterior de su último movimiento.

| Tipo | Cuándo se registra | Fecha |
|---|---|---|
| Saldo inicial | Alta del proveedor con cuenta corriente distinta de 0 | Del día |
| Ajuste manual | Edición del proveedor que cambia la cuenta corriente (la diferencia) | Del día |
| Compra / Edición de compra / Anulación de compra | Ver `compras.md` | De la compra / del día |
| Pago / Edición de pago / Anulación de pago | Ver `pagos-compras.md` | Del pago / del día |
| Carga de vacíos / Devolución de vacíos / Edición de vale de vacíos / Eliminación de vale de vacíos | Ver `vacios.md` | Del vale / del día |
| Cheque de cliente rechazado | Rechazo de un cheque de cliente endosado a un proveedor | Del día |
| Cheque propio rechazado / Cheque propio anulado | Rechazo o anulación de un cheque emitido que estaba en un pago | Del día |

- Una operación que no cambia la cuenta (importe 0) no registra movimiento.
- Cada movimiento apunta a lo que lo generó: la compra, el pago, el vale de vacíos o el cheque. Un vale de vacíos eliminado deja su movimiento sin el vale, como registro.
- Los movimientos se ven en el detalle de la compra y en el del pago (sección **Cuenta corriente del proveedor**). Las operaciones cargadas antes de DEV-158 no tienen movimientos.
- La base de datos controla que el saldo posterior sea el anterior más el importe, y que cada movimiento tenga un solo origen.

## Validaciones importantes
- El nombre es obligatorio y no se puede repetir.
- **No se puede eliminar un proveedor que tiene compras, pagos o movimientos de vacíos.** El sistema dice qué registros tiene, por ejemplo: "No se puede eliminar el proveedor X porque tiene compras y pagos: eliminarlo borraría ese historial." Cuenta cualquier pago, también uno anulado.
- Un proveedor sin esos registros (por ejemplo, solo con contactos) se puede eliminar; se eliminan también sus contactos.
- La base de datos también lo impide: las compras, los pagos y los movimientos de vacíos tienen la relación con el proveedor protegida, así que nunca se borran en cascada.

## Pantallas involucradas
- Proveedores (listado), con el diálogo de eliminar.
- Detalle del proveedor, con el diálogo de eliminar.
- Formulario de alta y edición.

## Endpoints
- `GET/POST /api/supplier/`
- `GET/PUT/PATCH/DELETE /api/supplier/<id>/`: el `DELETE` responde 400 con el motivo si el proveedor tiene compras, pagos o movimientos de vacíos.

## Consideraciones
- Hasta DEV-153 eliminar un proveedor borraba en cascada sus compras, pagos y movimientos de vacíos, y dejaba cheques inconsistentes: los cheques de clientes endosados seguían como endosados sin pago, y los cheques propios recuperaban el saldo usado.
- Eliminar un mercado tampoco borra sus proveedores (ver `mercados.md`).
- Los movimientos de la cuenta corriente se borran con el proveedor. Solo puede pasar con un proveedor sin compras, pagos ni vacíos, que como mucho tiene su saldo inicial y sus ajustes manuales.
- Es el mismo criterio que con clientes: un cliente con facturas o pagos no se puede eliminar (ver `clientes.md`).
