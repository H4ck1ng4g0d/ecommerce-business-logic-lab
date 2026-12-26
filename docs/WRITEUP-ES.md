# Integridad económica en APIs de e-commerce: tres fronteras de lógica de negocio

**Caso práctico de Application Security · laboratorio educativo ficticio · Python / FastAPI / SQLite**

## Resumen

Este caso estudia tres invariantes: un SKU debe conservar su precio autorizado, un cupón de un solo uso no debe acumularse y un pedido no puede pasar a `PLACED` sin cumplir las precondiciones. Cada escenario contiene un endpoint vulnerable, otro seguro, un baseline, una mutación controlada y un Oracle independiente que consulta SQLite.

Los productos y los importes son ficticios. El laboratorio no ataca ninguna tienda real ni procesa pagos: el impacto demostrado es **la modificación del carrito o del estado local**, no una compra real.

## Arquitectura y frontera de confianza

```text
Cliente HTTP / proxy
        |
        v
Endpoints FastAPI ----> SQLite: baskets + lines
        |                       ^
        +---- GET /oracle/{mode}+

Controlado por cliente: sku, price_id, cantidad, cupón, transición solicitada.
Autoridad del backend: precio por catálogo, unicidad de cupón, transiciones permitidas.
```

La frontera se rompe cuando un parámetro económico del cliente se considera autoridad sin verificar las reglas persistidas en el servidor.

## Escenario A — Asociación incorrecta producto / precio

**Invariante:** La chaqueta premium (`sku-premium`) cuesta 9000 céntimos aunque el cliente envíe otro `price_id`. La sudadera básica cuesta 2200 céntimos.

**Hipótesis:** Si el servidor identifica el producto por `sku` pero determina el precio de forma independiente mediante `price_id`, se podrá asociar un artículo caro a un precio barato.

**Baseline:** `sku-premium` + `price-premium` produce una línea de 9000 céntimos.

**Mutación mínima:** Mantener `sku-premium` y cambiar únicamente `price_id` a `price-basic`.

**Oracle:** `/oracle/vulnerable` conserva `sku-premium` a 2200 céntimos; `/oracle/safe` lo conserva a 9000 céntimos.

**Causa y mitigación:** El backend vulnerable desacopla identidad y precio. La versión segura calcula el importe desde el SKU autorizado en el catálogo, ignorando el precio contradictorio enviado por el cliente.

## Escenario B — Acumulación de cupones

**Invariante:** `SAVE10` puede aplicarse una sola vez por carrito. En este ejemplo aporta un 10 % de descuento.

**Hipótesis:** Repetir un cupón válido puede generar descuentos acumulativos si no se controla su uso previo.

**Baseline:** Añadir un producto premium de 9000 céntimos y aplicar una vez `SAVE10`: total 8100.

**Prueba mínima:** Repetir exactamente la aplicación del cupón.

**Oracle:** El carrito vulnerable registra dos aplicaciones y un total de 7200; el seguro rechaza la segunda con 409 y mantiene una aplicación y un total de 8100.

**Causa y mitigación:** Falta de unicidad o idempotencia. La versión segura consulta el estado de aplicación. En producción, la unicidad debe imponerse transaccionalmente y deben verificarse elegibilidad, combinaciones y redondeos.

## Escenario C — Salto de estado de checkout

**Invariante:** Pasar a `PLACED` requiere al menos un artículo y un marcador de autorización de pago ficticio.

**Hipótesis:** Una transición indicada por el cliente podría omitir comprobaciones de estado o pago.

**Baseline:** Tras el reset, estado `CART`, sin artículos y sin autorización.

**Prueba mínima:** Solicitar directamente `PLACED`.

**Oracle:** La versión vulnerable persiste `PLACED` con `payment_authorized=false`. La segura devuelve 409 y sigue en `CART`. Tras añadir un artículo y establecer el marcador de laboratorio, sí se permite avanzar.

**Matiz:** El marcador de pago es **un booleano ficticio**. No existe pasarela de pago ni cobro real.

## Hunter's Loop y el Oracle

1. Elegir operación e invariante.
2. Definir frontera: **Valor** en precio/cupón, **Estado** en checkout.
3. Registrar un baseline legítimo.
4. Cambiar una variable o repetir una operación.
5. Consultar el estado persistido de forma independiente con `GET /oracle/{mode}`.
6. Clasificar `CONFIRMED` cuando se viola el invariante del **laboratorio** y `PASSED` cuando el estado final permanece correcto.

Un HTTP 200 no demuestra impacto. Tampoco un error prueba que la operación careciera de efectos. Decide siempre el Oracle.

## Resumen de remediaciones

- **Precios:** obtener los importes exclusivamente del catálogo servidor y revalidarlos en checkout.
- **Cupones:** aplicar reglas de unicidad, compatibilidad y elegibilidad bajo transacciones.
- **Checkout:** utilizar una máquina de estados controlada por backend, con confirmación confiable del pago, comprobaciones de autorización, stock y transiciones atómicas.
- **Testing:** añadir pruebas automatizadas que verifiquen el estado final de la base de datos.

## Reproducción

Consulta [ejercicios HTTP](HTTP-EXERCISES.md) y ejecuta `python -m unittest discover -s tests -v` para reproducir los nueve tests.

**Conclusión:** las reglas económicas pertenecen al backend y el resultado se demuestra con estado persistido, no con el código HTTP.
