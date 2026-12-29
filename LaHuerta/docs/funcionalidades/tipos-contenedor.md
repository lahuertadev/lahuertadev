# Tipos de contenedor

## Objetivo
Administrar los envases en que vienen los productos (Cajón, Jaula, Bolsa…), con su abreviatura y si **llevan vacío**: si el envase se devuelve al proveedor y por eso se carga en Vacíos.

## Alcance
- Incluye: listado, alta, edición y eliminación de tipos de contenedor, en la pantalla **Catálogos › Tipos de contenedor** (`/container-type`).
- No incluye: la carga de productos, que elige el tipo de contenedor en su formulario, ni los movimientos de vacíos (ver `vacios.md`).

## Flujo de uso
1. Entrar a **Catálogos › Tipos de contenedor**. Cada tipo es una tarjeta con su descripción, su abreviatura y, abajo, la etiqueta azul "Lleva vacío" o la gris "Sin vacío". Se muestran en dos grupos, cada uno en orden alfabético: arriba **Del sistema** y abajo, separados por una línea, **Agregados** (los que cargó el negocio).
2. Para agregar uno, tocar **Nuevo tipo de contenedor**, completar descripción y abreviatura, indicar si lleva vacío (arranca en Sí) y guardar (✓ o Enter).
3. Para editarlo, tocar el lápiz de la tarjeta, cambiar los datos y guardar. Escape o ✕ cancela.
4. Para eliminarlo, tocar el tacho y confirmar.
5. El buscador filtra por descripción y por abreviatura.

## Validaciones importantes
- Descripción (hasta 10 caracteres) y abreviatura (hasta 5) son obligatorias.
- La descripción no se puede repetir: "Ya existe un tipo de contenedor con esa descripción." Editar sin cambiar la descripción no cuenta como repetida.
- La descripción se guarda con mayúscula inicial en cada palabra y sin espacios repetidos, sin importar cómo se tipee ("CAJA  chica" queda "Caja Chica"). La abreviatura se guarda como se escribe.
- Los registros del sistema (Cajón, Bolsa, Jaula, Bandeja, Unidad, Riestra, Caja) tienen candado: no se editan ni se eliminan.
- No se puede eliminar un tipo de contenedor que tiene productos o que está cargado en algún movimiento de vacíos.
- No se puede dejar de pedir vacío en un tipo de contenedor que tiene movimientos de vacíos: su saldo con los proveedores quedaría sin poder corregirse desde Vacíos. Pasar de "Sin vacío" a "Lleva vacío" sí se puede siempre.

## Pantallas involucradas
- Catálogos › Tipos de contenedor.
- Productos (formulario y detalle), que usan el tipo de contenedor.
- Vacíos, que solo ofrece los tipos que llevan vacío.

## Endpoints
- `GET/POST /api/container_type/`
- `GET/PUT/DELETE /api/container_type/<id>/`

## Consideraciones
- La pantalla usa el componente de catálogos (`components/Catalog`). "Lleva vacío" es un campo Sí/No del catálogo (`type: 'switch'`, con `components/Switch`): en la tarjeta muestra la etiqueta de su valor (`badges`).
