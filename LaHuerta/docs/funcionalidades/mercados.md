# Mercados

## Objetivo
Administrar los mercados donde están los puestos de los proveedores (Central, 3 de Febrero…), sin riesgo de perder proveedores ni sus datos al eliminar uno.

## Alcance
- Incluye: listado, alta, edición y eliminación de mercados, en la pantalla **Catálogos › Mercados** (`/market`).
- No incluye: la asignación del mercado a cada proveedor, que se elige en el formulario del proveedor.

## Flujo de uso
1. Entrar a **Catálogos › Mercados**. Cada mercado es una tarjeta con su descripción. Se muestran en dos grupos: arriba **Del sistema** (con candado) y abajo, separados por una línea, **Agregados** (los que cargó el negocio).
2. Para agregar uno, tocar **Nuevo mercado**, escribir la descripción y guardar (✓ o Enter).
3. Para editarlo, tocar el lápiz de la tarjeta, cambiar la descripción y guardar. Escape o ✕ cancela.
4. Para eliminarlo, tocar el tacho y confirmar.

## Validaciones importantes
- La descripción es obligatoria y no se puede repetir: "Ya existe un mercado con esa descripción."
- La descripción se guarda como un nombre de lugar, sin importar cómo se tipee: mayúscula inicial en cada palabra, los conectores "de", "del" e "y" en minúscula salvo al principio y las abreviaturas con punto ("LINIERS" queda "Liniers", "3 DE FEBRERO" queda "3 de Febrero", "gral rodríguez" queda "Gral. Rodríguez"). Es la misma normalización de las direcciones de los clientes (`capitalize_address` de `core/text.py`).
- La comparación contra los existentes se hace con la descripción ya normalizada: "LINIERS" y "Liniers" son el mismo mercado.
- Los mercados del sistema (Central y 3 de Febrero) tienen candado: no se editan ni se eliminan.
- No se puede eliminar un mercado que tiene proveedores: "No se puede eliminar el mercado porque tiene proveedores asociados." Primero hay que cambiarles el mercado a esos proveedores.
- Eliminar un mercado nunca borra proveedores: la base de datos también lo impide (relación protegida), así que no se pierden sus compras, pagos, movimientos de vacíos ni contactos.

## Pantallas involucradas
- Catálogos › Mercados.
- Proveedores (listado y formulario), que usan el mercado.

## Endpoints
- `GET/POST /api/market/`
- `GET/PUT/PATCH/DELETE /api/market/<id>/`

## Consideraciones
- La pantalla usa el componente de catálogos (`components/Catalog`).
- Antes (hasta DEV-160) eliminar un mercado borraba en cascada sus proveedores y todo lo que dependía de ellos.
