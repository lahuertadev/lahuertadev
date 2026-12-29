# Condiciones de IVA

## Objetivo
Administrar las condiciones frente al IVA de los clientes (Resp. Inscripto, Monotributo, Exento, Cons. Final…), que definen cómo se les factura.

## Alcance
- Incluye: listado, alta, edición y eliminación de condiciones de IVA, en **Catálogos › Condiciones de IVA** (`/condition-iva-type`).
- No incluye: la asignación de la condición a cada cliente, que se elige en el formulario del cliente.

## Flujo de uso
1. Entrar a **Catálogos › Condiciones de IVA**. Cada condición es una tarjeta con su descripción. Se muestran en dos grupos: arriba **Del sistema** (con candado) y abajo, separados por una línea, **Agregados** (las que cargó el negocio).
2. Para agregar una, tocar **Nueva condición de IVA**, escribir la descripción y guardar (✓ o Enter).
3. Para editarla, tocar el lápiz de la tarjeta, cambiar la descripción y guardar. Escape o ✕ cancela.
4. Para eliminarla, tocar el tacho y confirmar.

## Validaciones importantes
- Solo un administrador puede crear, editar o eliminar condiciones de IVA. Los empleados las ven, pero no las cambian.
- La descripción es obligatoria (hasta 20 caracteres) y no se puede repetir: "Ya existe una condición de IVA con esa descripción."
- La descripción se guarda con mayúscula inicial en cada palabra y sin espacios repetidos, sin importar cómo se tipee ("sujeto EXENTO" queda "Sujeto Exento"). Las abreviaturas con punto se mantienen ("Resp. Inscripto"). La comparación contra los existentes se hace con la descripción ya normalizada (DEV-145).
- Las condiciones del sistema (Resp. Inscripto, Monotributo, Exento, Cons. Final, Resp. No Insc., No Categorizado) tienen candado: no se editan ni se eliminan.

## Pantallas involucradas
- Catálogos › Condiciones de IVA.
- Clientes (formulario y detalle), que usan la condición.
- Facturación: el código de ARCA de la condición (`codigo_afip`) se informa al emitir la factura.

## Endpoints
- `GET/POST /api/type_condition_iva/`
- `GET/PUT/DELETE /api/type_condition_iva/<id>/`

## Consideraciones
- La pantalla usa el componente de catálogos (`components/Catalog`).
- Los clientes están en cascada con su condición de IVA.
- Las condiciones cargadas antes de DEV-145 se normalizaron con la migración `tipo_condicion_iva/0007_capitalizar_datos_existentes`.
