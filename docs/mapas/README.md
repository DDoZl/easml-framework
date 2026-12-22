# Mapas de flujo EASML

Mapas vectoriales (SVG) generados con Graphviz a partir de su fuente `.dot`.
SVG pesa poco y escala sin pixelarse.

## Flujo de UI

Pantallas, overlays y transiciones de la SPA (`frontend/js/app.js`):
portada, menú, mapa, módulo, guía, combate, minijuegos, jefes/panteón,
tutorial, modales, Swagger y atajos de teclado.

![Flujo de UI](flujo-ui.svg)

Fuente: [`flujo-ui.dot`](flujo-ui.dot)

## Interacción de ZEUS (módulo `trojan`)

Recorrido completo de ZEUS: entrada al módulo, LUCHAR, reglas del combate
por turnos contra la API local `:8005`, servidor origen de payloads,
quiz/progresión y scripts CLI del módulo.

![Interacción de ZEUS](interaccion-zeus.svg)

Fuente: [`interaccion-zeus.dot`](interaccion-zeus.dot)

## Regenerar

```bash
dot -Tsvg docs/mapas/flujo-ui.dot -o docs/mapas/flujo-ui.svg
dot -Tsvg docs/mapas/interaccion-zeus.dot -o docs/mapas/interaccion-zeus.svg
```

Convención para futuros módulos: `docs/mapas/interaccion-<slug>.dot` +
`docs/mapas/interaccion-<slug>.svg`.
