# Categorías

## Objetivo
Administrar las categorías en que se agrupan los productos (Frutas, Verduras, Procesados…).

## Alcance
- Incluye: listado, alta, edición y eliminación de categorías, en **Catálogos › Categorías** (`/category`).
- No incluye: la asignación de la categoría a cada producto, que se elige en el formulario del producto.

## Flujo de uso
1. Entrar a **Catálogos › Categorías**. Cada categoría es una tarjeta con su descripción. Se muestran en dos grupos: arriba **Del sistema** (con candado) y abajo, separados por una línea, **Agregados** (las que cargó el negocio).
2. Para agregar una, tocar **Nueva categoría**, escribir la descripción y guardar (✓ o Enter).
3. Para editarla, tocar el lápiz de la tarjeta, cambiar la descripción y guardar. Escape o ✕ cancela.
4. Para eliminarla, tocar el tacho y confirmar.

## Validaciones importantes
- La descripción es obligatoria (hasta 20 caracteres) y no se puede repetir: "Ya existe una categoría con esa descripción."
- La descripción se guarda con mayúscula inicial en cada palabra y sin espacios repetidos, sin importar cómo se tipee ("frutas SECAS" queda "Frutas Secas"). La comparación contra los existentes se hace con la descripción ya normalizada (DEV-145).
- Las categorías del sistema (Frutas, Verduras, Procesados) tienen candado: no se editan ni se eliminan.
- No se puede eliminar una categoría que tiene productos: "La categoría seleccionada tiene productos asociados". Primero hay que cambiarles la categoría a esos productos.

## Pantallas involucradas
- Catálogos › Categorías.
- Productos (listado, filtro y formulario), que usan la categoría.

## Endpoints
- `GET/POST /api/category/`
- `GET/PUT/DELETE /api/category/<id>/`

## Consideraciones
- La pantalla usa el componente de catálogos (`components/Catalog`).
- Las categorías cargadas antes de DEV-145 se normalizaron con la migración `categoria/0004_capitalizar_datos_existentes`.
