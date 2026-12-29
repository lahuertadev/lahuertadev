# Tipos de gasto

## Objetivo
Administrar los tipos en que se clasifican los gastos (Transporte, Sueldos, Alquiler…), para que cada negocio sume los que necesita.

## Alcance
- Incluye: listado, alta, edición y eliminación de tipos de gasto, en la pantalla **Catálogos › Tipos de gasto** (`/expense-type`).
- No incluye: la carga de gastos, que elige el tipo en su formulario (**Finanzas › Gastos**).

## Flujo de uso
1. Entrar a **Catálogos › Tipos de gasto**. Cada tipo es una tarjeta con su descripción. Se muestran en dos grupos, cada uno en orden alfabético: arriba **Del sistema** y abajo, separados por una línea, **Agregados** (los que cargó el negocio).
2. Para agregar uno, tocar **Nuevo tipo de gasto**, escribir la descripción y guardar (✓ o Enter).
3. Para editarlo, tocar el lápiz de la tarjeta, cambiar la descripción y guardar. Escape o ✕ cancela.
4. Para eliminarlo, tocar el tacho y confirmar.
5. El buscador filtra por descripción.

## Validaciones importantes
- La descripción es obligatoria (hasta 50 caracteres) y no se puede repetir: "Ya existe un tipo de gasto con esa descripción." Editar sin cambiar la descripción no cuenta como repetida.
- La descripción se guarda con mayúscula inicial en cada palabra y sin espacios repetidos, sin importar cómo se tipee ("FLETES y acarreos" queda "Fletes Y Acarreos"). La comparación contra los existentes se hace con la descripción ya normalizada.
- Los registros del sistema tienen candado: no se editan ni se eliminan.
- No se puede eliminar un tipo de gasto que tiene gastos cargados: "El tipo de gasto seleccionado tiene gastos cargados". Primero hay que cambiarles el tipo a esos gastos. (Borrarlo eliminaría también sus gastos.)

## Pantallas involucradas
- Catálogos › Tipos de gasto.
- Gastos (listado y formulario), que usan el tipo de gasto.

## Endpoints
- `GET/POST /api/type_expense/`
- `GET/PUT/DELETE /api/type_expense/<id>/`

## Consideraciones
- La pantalla usa el componente de catálogos (`components/Catalog`).
- Es el único catálogo de DEV-85 con pantalla. Tipo de pago, tipo de factura, tipo de venta (Bulto/Unidad) y estado de cheque no tienen: el sistema depende de sus valores (lógica de pagos y cheques, códigos de AFIP, cálculo de precios), así que no se pueden agregar ni cambiar a mano.
