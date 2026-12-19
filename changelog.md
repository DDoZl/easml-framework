# Changelog

## [1.0.1B] - 2026-12-19 (pre-release)

Nueva fase **B**: reinicio del versionado tras la fase A (`v5.0.0`). Se
borran todos los tags/releases anteriores (había divergencias entre ambos)
y esta versión queda como única referencia. Aún no terminada: se publica
como pre-release (sufijo `B` en el tag).

### Added
- contratos neutros `contracts/v1/` (schemas catálogo/progreso/eventos,
  protocolo `lab-script-v1`, fixtures) y catálogo como datos en
  `data/catalogo.json` (fuente única, sin derivar nombres)
- `app/` en capas dominio/aplicación/adaptadores; `modulos/common/` partido
  en `salida`/`archivos`/`runtime` con `utils.py` como fachada compatible
- diagramas como JPG nativos en GitHub con fuente `.mmd` versionada
  (`scripts/generar_diagramas.py`)
- `SECURITY.md`: versiones soportadas, reporte privado vía advisories y
  alcance propio de un laboratorio de simulación confinada
- tests de caracterización sandbox (`tests/test_sandbox.py`): setup ->
  simulación → defensa → restauración verificada por hashes

### Changed
- GUI **Flet → Tkinter** (stdlib, paridad completa: portada, historia, mapa,
  jefes/panteón, ajustes, combate, quiz, guía nativa por secciones);
  entrypoint `python -m app`; empaquetado con PyInstaller directo
  (`scripts/build.py`, sin Flutter)
- la documentación vive en la **GitHub Wiki** (`easml-framework.wiki`:
  Home, Instalación, Interfaz, Gobernanza, Descargas, Nuevo-Modulo),
  enlazando a los README de módulos sin duplicarlos
- `generar_indice.py` deja de generar la wiki: ahora solo valida el catálogo
- workflows con mínimo privilegio (`contents: read`; `write` solo en el job
  que publica el release); CodeQL queda en el default setup reducido a
  `python`+`actions` (sin leg `javascript-typescript`)

### Removed
- `web/` (Astro/Vercel; proyecto eliminado también en Vercel), `gui_flet/`,
  `flet_main.py`, `scripts/auditar_flet.py` y la dependencia `flet`
  (runtime solo stdlib)
- `LEEME-alpha.txt` (el paquete de release lleva el `README.md` real)
- `modulos/common/cleanup.py` (duplicado sin llamantes); `utils.cleanup`
  ahora confina los patrones al laboratorio

### Fixed
- alertas de code scanning `missing-workflow-permissions` cerradas
- errores falsos del leg `javascript-typescript` de CodeQL tras borrar
  `web/`: fuera ese lenguaje del análisis (no hay JS/TS en el repo)

## [1.0.0.0-alpha] - 2026-10-03 (pre-release, reboot juego)

Reboot: la era laboratorio 5.x queda congelada abajo; el juego parte en 1.x
con versionado de 4 números (`Mayor.Menor.Parche.Build`, calza con
`--file-version n.n.n.n` de Windows).

### Added
- modo historia por turnos: héroe vs 14 bichos (todas las amenazas con alias
  punk por era: EISENHORSE, GHOSTTAPE, RUSTLOCK...) y captura de sombras
- menú JUGAR/CONTINUAR + mapas por historia CIA + JEFES/Panteón + AJUSTES
  (DLC, resets separados arena/progreso, rutas activas)
- combate ATACAR/ANALIZAR/PARCHEAR/CAPTURAR con daño verificado en arena
  (sin verificación no hay daño) y HP = integridad real
- tema único red_neon oscuro, set chibi 128px (14 + sombras), sin modo claro
- progreso en `lab_data/progreso.json` (separado de la arena)
- `lab_setup.py --status`, rutas deterministas (fin del duplicado),
  logs únicos en `lab_data/logs/`
- release: metadatos exe (empresa/versión/descripción), SHA256, zip con
  arena pre-creada en Windows, LEEME-alpha.txt, flag pre-release auto

### Changed
- `app/config.py`: capa juego por slug (core 6 + DLC 8, orden campaña,
  alias/era/salón); `MODULOS`/`NOMBRES_DEFENSA` intactos por compat
- header muestra alias + mundo/era/salón (adiós números CIS en UI)

## [5.0.0] - 2026-09-18

### Added
- GUI Flet (`gui_flet/` + `flet_main.py --web`) con paridad tkinter
- `scripts/auditar_flet.py`: valida API contra Flet instalado (CI)
- `docs/REQUISITOS.md`: RF/RNF con trazabilidad a tests
- wiki `web/` (Astro Starlight) generada desde READMEs + `modulos.json`
- empaquetado `flet pack` + `release.yml` (exe/tar.gz/zip por tag `v*`)
- `scripts/generar_indice.py --check-links` (14/14 refs vivas)
- CI: tests 3 OS x Python, ruff, bandit, pip-audit, build docs

### Fixed
- 10 URLs de referencia muertas reemplazadas (Wikipedia EN + MITRE ATT&CK)
- guia Flet con scroll propio; icono CIA oculto sin módulo; `page.update()` 1.0

### Removed
- GUI tkinter (`gui/`, `gui.py`), generador HTML (`core/convertir_guias.py`,
  14 `guia.html`) y deps `pillow/tkhtmlview/markdown`: solo queda Flet

## [3.2.0] - 2026-07-14

### Added
- generacion de iconos PNG para CIA, estado y checks en assets/
- URLs clickables en panel de contenido (webbrowser + tag_bind)
- changelog.md para historial de cambios

### Changed
- migracion a modo claro neobrutalista con bordes #1A1A1A
- dashboard, tutorial e info de modulos ahora usan widgets (Frame, Label, Card)
  en vez de texto plano en Text widget
- consola cambia a fondo oscuro #1A1A1A con texto verde #9ECE6A
- reemplazo de todos los emojis Unicode por iconos PNG o texto semantico
- eliminacion de CIS redundante en cuerpo del modulo (solo en header)
- correccion de caracter chino en desafio de keylogger

### Removed
- dependencia `textual` de requirements.txt
- todas las referencias a TUI/Textual en documentacion y diagramas

## [3.1.0] - 2026-07-14

### Added
- flujo de bugs documentado en AGENTS.md

### Changed
- requirements.txt: pillow, tkhtmlview, markdown como obligatorios
- AGENTS.md: entry point actualizado, requisitos sin opcionales

### Removed
- referencias TUI/Textual de README.md y AGENTS.md

## [3.0.0] - 2026-07-14

### Changed
- migracion completa de TUI (Textual) a GUI (tkinter)
