# Bancos

## Objetivo
Administrar los bancos que se eligen al cargar cheques de clientes y cheques propios.

## Alcance
- Incluye: listado, alta, edición y eliminación de bancos, en **Catálogos › Bancos** (`/bank`).
- No incluye: la carga de cheques, que elige el banco en su formulario.

## Flujo de uso
1. Entrar a **Catálogos › Bancos**. Cada banco es una tarjeta con su descripción.
2. Para agregar uno, tocar **Nuevo banco**, escribir la descripción y guardar (✓ o Enter).
3. Para editarlo, tocar el lápiz de la tarjeta, cambiar la descripción y guardar. Escape o ✕ cancela.
4. Para eliminarlo, tocar el tacho y confirmar.

## Validaciones importantes
- La descripción es obligatoria (hasta 50 caracteres) y no se puede repetir: "Ya existe un banco con esa descripción."
- La descripción se guarda con mayúscula inicial en cada palabra y sin espacios repetidos, sin importar cómo se tipee ("BANCO nación" queda "Banco Nación"). La comparación contra los existentes se hace con la descripción ya normalizada (DEV-145).
- Los bancos no tienen registros del sistema: todos se pueden editar.

## Pantallas involucradas
- Catálogos › Bancos.
- Cheques de clientes y Cheques propios, que usan el banco.

## Endpoints
- `GET/POST /api/bank/`
- `GET/PUT/PATCH/DELETE /api/bank/<id>/`

## Consideraciones
- La pantalla usa el componente de catálogos (`components/Catalog`).
- Un banco usado en un cheque propio no se puede eliminar (relación protegida). Los cheques de clientes, en cambio, están en cascada con su banco.
- Los bancos cargados antes de DEV-145 se normalizaron con la migración `banco/0002_capitalizar_datos_existentes`.
