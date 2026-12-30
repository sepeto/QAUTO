---
name: tienda
description: Preset «Tienda online». Para webs que venden: catálogo, ficha, carrito y pago.
---

# Preset · Tienda online

Para webs que venden: catálogo, ficha, carrito y pago.

## Foco de la auditoría
- Buscar o filtrar, abrir una ficha, añadir al carrito y llegar al pago (sin pagar de verdad salvo entorno de pruebas).
- Precios, gastos y totales coherentes en todas las pantallas.
- Carga de la ficha y del listado, sobre todo en móvil.

## Las dos métricas propias del juicio
- **camino_a_la_compra** — ¿La prueba cubre un tramo que lleva a comprar?
- **coherencia_de_precios** — ¿Se comprobó que el precio que se ve es el que se cobra?

`python -m qauto estado crear --preset tienda` ya compone la escala del juez con ellas.
