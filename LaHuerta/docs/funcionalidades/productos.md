# Productos

## Objetivo
Administrar los productos que se compran y se venden (frutas, verduras, procesados), con su categoría, el contenedor en que vienen y la unidad en que se venden.

## Alcance
- Incluye: listado con filtros, alta, edición, detalle y eliminación de productos, en **Catálogos › Productos** (`/product`).
- No incluye: los precios, que se cargan en las listas de precios, ni los catálogos que usa el producto (categorías, tipos de contenedor y de unidad), que tienen su propia pantalla.

## Flujo de uso
1. Entrar a **Catálogos › Productos**. El listado se filtra por producto, categoría y tipo de contenedor.
2. Para agregar uno, tocar el botón de alta, completar el formulario y confirmar:
   - **Descripción**, **Categoría**, **Tipo de contenedor** y **Tipo de unidad** (obligatorios).
   - Según la medición del tipo de unidad: **Cantidad por bulto** si se mide por cantidad, o **Peso aproximado** si se mide por peso. El que corresponde es obligatorio.
3. Para ver o editar un producto, abrir su detalle o el lápiz del listado.
4. Para eliminarlo, tocar el tacho y confirmar.

## Validaciones importantes
- La descripción es obligatoria (hasta 30 caracteres) y no se puede repetir, sin importar mayúsculas: si ya existe, el backend responde 400 con "Producto con esa descripción ya existe." y el formulario lo muestra en el campo Descripción, sin perder el resto de lo cargado (DEV-146). Cualquier otro error al guardar se avisa con un mensaje emergente.
- La descripción se guarda con mayúscula inicial en cada palabra y sin espacios repetidos, sin importar cómo se tipee ("tomate PERITA" queda "Tomate Perita"), al crear y al editar. La comparación contra los existentes se hace con la descripción ya normalizada, así que "tomate perita" y "Tomate Perita" son el mismo producto (DEV-145).
- Cada palabra se capitaliza: "kg" dentro de la descripción queda "Kg". Los números romanos van en mayúscula ("II").
- No se puede eliminar un producto que está en una lista de precios, en una factura o en una compra: "El producto está asociado a una lista de precios y no puede ser eliminado." (o factura / compra).

## Pantallas involucradas
- Catálogos › Productos (listado, formulario y detalle).
- Listas de precios, Facturación y Compras, que eligen productos.

## Endpoints
- `GET/POST /api/product/` — el listado acepta `description`, `category` y `container_type` (búsqueda parcial).
- `GET/PUT/PATCH/DELETE /api/product/<id>/`

## Consideraciones
- La normalización la hace el backend (`CapitalizedFieldsMixin` en `ProductCreateSerializer` y `ProductUpdateSerializer`), así que aplica a cualquier cliente de la API.
- El control de repetidos es un `UniqueValidator` (`lookup='iexact'`) en los mismos serializers y corre después de la normalización. Al editar, el producto no se compara consigo mismo.
- Los productos cargados antes de DEV-145 se normalizaron con la migración `producto/0003_capitalizar_datos_existentes`.
