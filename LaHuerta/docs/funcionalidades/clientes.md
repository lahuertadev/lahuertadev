# Clientes

## Objetivo
Registrar a los clientes a los que se les vende: sus datos fiscales, dónde se les factura y dónde se les entrega, cómo se les factura y su saldo de cuenta corriente.

## Alcance
Incluye:
- Alta, edición, detalle y eliminación de clientes.
- Dirección de facturación y, opcionalmente, una dirección de entrega distinta (DEV-136), buscadas con Google y con su ubicación en el mapa (DEV-162).
- Lista de precios opcional (DEV-135) y saldo inicial de cuenta corriente.
- Varios contactos por cliente, cada uno con teléfono, descripción y email (DEV-119, ver `contactos.md`).

No incluye:
- Facturas, remitos ni pagos del cliente (ver `facturacion.md`).

## Flujo de uso
1. En Clientes, tocar **Nuevo cliente**.
2. Cargar CUIT, razón social y, si tiene, nombre de fantasía.
3. En la sección **Dirección**, grupo **Facturación**, escribir la calle y el número en el buscador y elegir la dirección entre las sugerencias de Google. La localidad, el partido, la provincia y el código postal se completan solos, y el mapa de al lado marca el punto con un pin: se puede mover el mapa y arrastrar el pin para ajustarlo. Antes de elegir, el mapa ya se ve, centrado en Ciudadela y sin pin. Si hace falta, escribir el piso o depto ("3° B", "Local 2"; hasta 20 caracteres), que sale en la factura y el remito. Lo que sirve para encontrar el lugar ("portón verde, tocar timbre 2") va en **Referencia para la entrega**, que se ve en el detalle del cliente pero no sale en la factura ni en el remito.
   - Si la dirección no aparece, **¿No la encontrás? Cargala a mano** habilita escribir la calle, la localidad, el partido, la provincia y el código postal. Se guarda sin ubicación en el mapa.
4. Debajo, dejar el interruptor **¿Se entrega en otra dirección?** en No si se le entrega en la dirección de facturación. Si se le entrega en otro lugar, pasarlo a Sí: aparece el grupo **Entrega**, con su propio buscador y mapa.
5. Elegir la condición de IVA y si se le factura con lista de precios (y cuál).
6. Cargar el saldo inicial (si tiene) y la fecha de inicio de ventas.
7. En **Contacto**, cargar el teléfono y, si se quiere, una descripción (para qué es) y un email. Con **Agregar contacto** se suman más teléfonos.
8. Elegir el estado.
9. Tocar **Registrar Cliente**. Desde el listado se puede ver el detalle, editar o eliminar cada cliente.

## Validaciones importantes
- CUIT de 11 números, único.
- Razón social única; se compara ya normalizada (mayúsculas, "S.A.", "S.R.L.").
- La dirección de facturación es obligatoria: calle, localidad y provincia. El partido, el código postal, el piso/depto, la referencia y la ubicación son opcionales. El piso/depto admite hasta 20 caracteres y la referencia, hasta 150.
- Las coordenadas llegan las dos juntas (latitud y longitud) o ninguna.
- Las direcciones cargadas a mano (de facturación y de entrega: calle, piso/depto, localidad, partido y provincia) se guardan con mayúscula inicial en cada palabra, con los conectores "de", "del" e "y" en minúscula salvo al principio ("Tres de Febrero", "Lomas del Palomar", "Av. de Mayo"), y con las abreviaturas escritas de una sola forma, sin importar cómo se tipeen: "av", "AV" o "av." quedan "Av.". Las abreviaturas llevan punto (Av., Avda., Bv., Bvar., Pje., Diag., Gral., Cnel., Tte., Pte., Dr., Ing., Gdor., Sta., Sto., Nro., Esq., Dpto. —"dto", "dpto" y "depto" quedan todos "Dpto."—, Mz., Mza.); los símbolos y las siglas no (Km, PB, UF, PH, S/N, CABA). La lista está en `core/text.py` (`ADDRESS_ABBREVIATIONS` y `ADDRESS_CONNECTORS`) y también se aplica a la dirección del perfil de usuario. Las que vienen de Google se guardan como llegan, salvo el piso/depto, que siempre se escribe a mano. La referencia para la entrega se guarda como se escribe.
- Dirección de entrega: con el interruptor en Sí, se valida igual que la de facturación.
- Con lista de precios en Sí, la lista es obligatoria.
- Al menos un contacto, con teléfono. Descripción (hasta 50 caracteres) y email son opcionales.
- No se puede eliminar un cliente con facturas o pagos: se lo marca como inactivo.

## Pantallas involucradas
- Listado de clientes (`/client`): muestra la calle, el número y la localidad; el filtro Dirección busca en la dirección completa, la localidad y el partido. Solapas **Activos** e **Inactivos** debajo del título (entra en Activos). Muestra el nombre de fantasía (o la razón social si no tiene), cortado con "…" después de 28 caracteres, completo en el tooltip. Detalle, Editar y Eliminar van en la columna Acción.
- Alta y edición (`/client/create`, `/client/edit/:id`).
- Detalle (`/client/detail/:id`): en la sección Dirección muestra la de facturación y, en Entrega, la dirección de entrega o "Igual a la de facturación". Cada una con sus datos, el mapa con el pin (si tiene ubicación) y el link "Ver en Google Maps".
- Factura, remito y factura impresa: muestran la calle, el número y el piso/depto, y la localidad (y en la factura, también el partido y la provincia). En Contacto, todos los contactos.
- En el listado, la columna Teléfono muestra el del primer contacto.

## Endpoints involucrados
- `GET/POST /api/client/`, `GET/PUT/PATCH/DELETE /api/client/:id/`. El listado acepta `cuit`, `searchQuery`, `address` y `state` (`ACTIVO` / `INACTIVO`).
- `contactos`: lista de `{id, numero, descripcion, email}` (ver `contactos.md`).
- `direccion` y `direccion_entrega`: objetos `{calle, numero, piso_depto, referencia, localidad, partido, provincia, codigo_postal, direccion_formateada, place_id, latitud, longitud}` (tabla `direccion`). Cada dirección es de un solo cliente: se crea, se modifica y se borra con él. `direccion_entrega` en `null` significa que se entrega en la dirección de facturación.
- Si no llega `direccion_formateada`, el backend la arma con la calle, el número, la localidad, el partido y la provincia.

## Consideraciones
- La dirección de entrega es un dato del cliente: las facturas y los remitos siguen mostrando la dirección de facturación.
- Al editar, el interruptor aparece en Sí si el cliente tiene dirección de entrega. Pasarlo a No la borra al guardar.
- Google Maps: el buscador usa Places API (New) y el mapa, Maps JavaScript API. Se llaman desde el navegador con la API key de `REACT_APP_GOOGLE_MAPS_API_KEY` (restringida al dominio) y el Map ID de `REACT_APP_GOOGLE_MAPS_MAP_ID` (sin él se usa el de prueba de Google). El backend no llama a Google.
- Sin API key, o si Google no responde, el formulario pasa a carga manual y avisa: el cliente se guarda igual, sin ubicación.
- La provincia "Ciudad Autónoma de Buenos Aires" se guarda así, pero en pantalla (formulario, detalle y factura) se muestra "CABA". En la carga a mano se ve y se edita tal cual se guarda. En CABA, la localidad es el barrio y el partido, la comuna.
- Los clientes cargados antes de DEV-162 pasaron a la tabla nueva con su calle, localidad, partido (el municipio) y provincia, sin ubicación. Al editarlos, el mapa avisa que la dirección no tiene ubicación hasta que se la busca y se la elige.
- El tutorial de Clientes recorre el buscador de la dirección y el interruptor de la dirección de entrega; el paso de su buscador solo aparece si se elige Sí. También el primer teléfono y el botón "Agregar contacto".
