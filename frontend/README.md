# Frontend EASML Framework (Vanilla JS + CSS nativo)

SPA en **JavaScript nativo (ES modules)** y **CSS puro**, sin frameworks
ni build step. Es un calco de la GUI Tkinter (`app/adaptadores/tk/`):
mismas pantallas, paleta, textos, flujo, foco de menús, consola, combate
y quiz. Se sirve en `http://localhost:3000`.

## Estructura

```
frontend/
├── index.html                  # Entry point SPA (HTML mínimo)
├── css/
│   ├── theme.css               # Tema red_neon (espejo de tk/theme.py)
│   ├── base.css                # Reset, tipografía escalada, botones, CyberScrollbar
│   ├── portada.css             # Portada (panel central + pie v1.0.1B)
│   ├── lab.css                 # Sidebar, header, acciones, consola y modales
│   ├── views.css               # Vistas (menú, mapa, combate, guía, quiz, Swagger)
│   └── swagger-dark.css        # Swagger UI adaptado a red_neon
├── vendor/swagger-ui/          # Swagger UI vendorizado (offline, sin CDN)
└── js/
    ├── app.js                  # LaboratorioApp: calco de tk/main.py
    ├── modules/
    │   ├── api.js              # Cliente del backend (:3000)
    │   ├── catalogo.js         # Catálogo (espejo de dominio/catalogo.py)
    │   ├── progreso.js         # Progreso v1 (espejo de dominio/progreso.py)
    │   ├── combate.js          # Combate por turnos contra la API local del módulo
    │   ├── quiz.js             # Motor/controlador de desafíos
    │   ├── desafio.js          # Diálogo modal del quiz (calco de tk/desafio.py)
    │   ├── modales.js          # Modales OPCIONES y SALIR (calco de tk/views.py)
    │   ├── views.js            # Vistas de contenido (calco de tk/views.py)
    │   ├── markdown.js         # Markdown-lite (calco de tk/markdown.py)
    │   ├── fondo.js            # Fondo de portada en canvas (calco de tk/fondo.py)
    │   ├── focus.js            # Foco de menús activo (calco de tk/main.py)
    │   ├── theme.js            # Constantes del tema y escala global
    │   ├── sonido.js           # Efectos WAV monocanal (assets/sonidos)
    │   ├── sonido_ui.js        # Sonido delegado de controles (puntero + teclado)
    │   ├── ui.js               # Helpers DOM (etiqueta, tarjeta, botón...)
    │   ├── client.js           # ModuleClient: HTTP al API local del módulo
    │   └── swagger.js          # Overlay Swagger UI por módulo (OpenAPI 3.0)
    └── components/
        └── scrollbar.js        # CyberScrollbar (calco de tk/scrollbar.py)
```

## Arquitectura

- Cada módulo del catálogo tiene su **API simulada en su propio puerto**
  (`8001`–`8014`). El combate del frontend la usa como motor: `LUCHAR`
  ejecuta `setup` + `simulate`, `ATACAR` llama a `defense`, `PARCHEAR`
  usa `setup` y el turno enemigo llama a `simulate`.
- `backend/server.py` (stdlib only) sirve el frontend en `:3000` y expone
  `/api/catalogo`, `/api/progreso` (payload JSON v1 persistido en
  `lab_data/easml.db`), `/api/arena/reset`, `/api/quiz/<slug>`,
  `/api/modulo/<slug>/guia` y `/api/rutas`.
- Sonido de UI: `sonido.js` reproduce en un solo canal (corta el efecto
  anterior); `focus.js` cubre los botones `.e-foco` y `sonido_ui.js` delega
  el resto de controles para puntero y teclado sin doble disparo. Respeta la
  preferencia `sonido` del progreso.
- Contrato por módulo: `GET /openapi.json` + Swagger UI (`GET /docs`),
  `GET /api/v1/status`, `POST /api/v1/setup`, `POST /api/v1/simulate`,
  `POST /api/v1/defense`, `POST /api/v1/cleanup`. La vista de módulo
  ofrece botones `OPENAPI` y `SWAGGER UI` para abrirlos desde el frontend.
- Todo es **simulado**: sin red externa, sin payloads reales.

## Ejecutar

```bash
python scripts/dev_servers.py     # backend :3000 + APIs de módulos :8001-:8014
# abrir http://localhost:3000
```

O por separado:

```bash
python backend/server.py          # frontend + catálogo en :3000
python api_servers/modulos_api.py # una API por módulo (8001-8014)
```
