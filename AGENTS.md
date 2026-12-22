# AGENTS.md

Laboratorio educativo de malware: 14 módulos independientes (simulación +
defensa + README) en Python, GUI **Tkinter** (+ Pillow para el fondo de la
portada) lanzada con
`python -m app`, la documentación vive en la [GitHub Wiki](https://github.com/DDoZl/easml-framework/wiki). Repo políglota a futuro: Python es
la incubadora de funcionalidades nuevas; TS/Rust/etc. entran por los puertos
de `contracts/v1/` solo con motivo (UI, memoria/seguridad, rendimiento).

## Comandos

```bash
python -m app                          # GUI Tkinter (sin display: xvfb-run en CI Linux)
python -m app --help|--clean           # sin importar Tk; --clean no borra el progreso
python core/lab_setup.py [--clean|--status]   # arena: 12 archivos en directorio_pruebas/
python -m unittest discover tests      # unittest, NO pytest
python -m unittest tests.test_tk       # ejecutor/tema/quiz sin display; widgets se saltean sin DISPLAY
python -m unittest tests.test_smoke.TestArchivosExistentes.test_lab_setup_exists  # un solo test
ruff check app core modulos/common scripts tests   # gate fase 1 (pyproject): solo E9,F821,F822
python scripts/generar_indice.py --check         # catálogo ↔ disco ↔ diagramas (CI)
python scripts/generar_indice.py --check-links   # refs HTTP vivas (manual, con red)
python scripts/generar_diagramas.py --check      # sin mermaid en READMEs, SVG+fuente .dot presentes
python scripts/build.py [version]      # PyInstaller local; canónico: tag v* → release.yml
python scripts/desktop_sidecar.py --home ~/.local/share/easml   # sidecar Electron (backend + APIs)
cd desktop && npm install && npm start # app Electron en dev (Node/npm + Python 3.10+)
bandit -r app core modulos/common scripts tests -ll   # CI security; la simulación se excluye a propósito
docker build -t easml-dev .                            # imagen dev reproducible (Debian baseline)
docker run --rm easml-dev xvfb-run -a python -m unittest discover tests
```

QA antes de cerrar un cambio (espeja CI): `unittest discover` → `ruff check …` →
`generar_indice.py --check` → `generar_diagramas.py --check` (+ `bandit …` de
`security.yml`). Las herramientas de desarrollo (`ruff`, `bandit`,
`pip-audit`, `pyinstaller`) están en `requirements-dev.txt`
(`pip install -r requirements-dev.txt`) o ya vienen en la imagen Docker.
`tests.test_chibis` se saltea si falta Pillow.

## Arquitectura

- **`contracts/v1/` es la frontera entre lenguajes:** schemas de catálogo/
  progreso/eventos, `protocolo-scripts.md` (`lab-script-v1`) y fixtures.
  La fuente de datos es **`data/catalogo.json`** (explícito: slug, script,
  defensa literal, CIA/CIS, URL, metadatos de juego, `runtime`, `protocolo`).
  No derivar nombres de archivos ni duplicar el catálogo en código/tests:
  `tests/test_smoke.py` lo deriva de ahí. El JSON se carga vía `Modulo(**raw)`
  (`app/dominio/catalogo.py`): campo nuevo en JSON/schema exige campo en el
  dataclass (clave desconocida = `TypeError`); `version: 1` y slug/`num` únicos.
  Ojo: `tests/test_config.py` sí fija conteos duros (14 módulos, 6 core, la
  campaña empieza en trojan): un módulo nuevo exige actualizarlos ahí.
- **`app/` es el paquete de la aplicación**, en capas:
  - `dominio/` puro (sin Tk/disco/procesos): `catalogo.py`, `progreso.py`
    (reglas + estado tipado), `combate.py` (salud inyectada), `quiz.py`.
  - `aplicacion/` — `puertos.py` (Protocols + `Evento` serializable) y
    `servicios.py` (casos de uso que orquestan los puertos).
  - `adaptadores/` — `disco.py` (rutas/`lab_setup`/progreso JSON v1),
    `proceso.py` (subprocess en dev, `runpy` en congelado; eventos
    `linea|fin|error`), `catalogo_json.py`, `fabrica.py` (único cableado:
    `crear_servicio()` instancia los adaptadores concretos; ni vistas ni
    servicios los instancian directo) y `tk/` (GUI desechable: `main` ventana,
    `views` builders, `desafio` diálogo quiz, `markdown` markdown-lite,
    `fondo` Canvas de portada pre-renderizado en Pillow con debounce en
    `<Configure>`, `theme`). `tk/` no contiene reglas de negocio.
- **`core/`**: `lab_setup.py` (único generador de la arena; su
  `GENERATOR_MAP` lo reutiliza el adaptador de disco) y `base_module.py`
  (ABCs `BaseThreat`/`BaseDefense`; hoy solo ransomware y wiper las usan).
- **`modulos/` NO es paquete.** Cada script es autónomo y ejecutable por ruta:
  `sys.path.insert(0, _DIR_RAIZ)` (3 niveles) e importa `modulos.common.*`.
  No existe `core/common.py` ni `gui/` ni `web/` (retirados: no resucitar).
  Módulo = carpeta **sin prefijo numérico** + `{slug}.py` + defensa con nombre
  propio + `README.md`. El número vive en `data/catalogo.json`, no en disco.
- **`modulos/common/`**: `paths.py` (única fuente de rutas: independiente del
  cwd; `EASML_HOME` redirige en tests solo si el directorio ya existe, y en
  congelado se ignora —manda el dir. del ejecutable—; ojo: si el árbol de
  `start` (p. ej. el repo, vía `lab_setup`) ya contiene `directorio_pruebas/`,
  ese `start` manda sobre `EASML_HOME`: los tests sandbox necesitan la arena
  del repo ausente), `salida.py`,
  `archivos.py`, `generators.py`, `runtime.py` (protocolo de scripts:
  `--help/--clean`, códigos, `EASML_RITMO=0` para tests). `utils.py` es la
  **fachada compatible** que re-exporta los nombres históricos (`LOG_LINES`,
  `log`, `banner`, `write_log`, …) — los scripts importan desde ahí.
  La migración al runtime es gradual: pilotos ransomware/keylogger; el resto
  conserva su `main()` propio hasta tocarlo.

## Invariantes que no se rompen

- **Confinamiento:** todo escribe solo en `directorio_pruebas/` y
  `lab_data/`. Nada de payloads reales ni red externa. Toda acción
  destructiva es reversible con `--clean`, y `--clean` **nunca** borra
  `lab_data/easml.db` (progreso SQLite; `/api/progreso` conserva el
  payload JSON v1) ni artefactos de otros módulos.
- **Logs siempre** en `lab_data/logs/{basename}.log` vía `write_log`.
- **Congelado (PyInstaller):** recursos en `_MEIPASS` (solo lectura:
  `modulos/`, `assets/`, `core/`, `data/`), escribible junto al ejecutable;
  los scripts corren en-proceso con `runpy` y `sys.exit` no mata la GUI.
  Cero rutas relativas al repo fuera de `paths.py`.
- **Tk**: nunca tocar widgets desde hilos; los eventos del ejecutor vuelven
  por `queue` + `after()`. Guía = `Listbox` de secciones + `Text` nativo
  renderizado por el markdown-lite de `tk/markdown.py`; `PhotoImage` no lee
  SVG/JPG: los diagramas van como marcador con su ruta. Foco de menús:
  `activeIndex` único compartido entre hover y teclado (↑↓/WS/Tab,
  Enter/Space); SALIR siempre con confirmación. Ajustes de UI persistidos
  en progreso v1 (`sonido`/`ui_scale`/`pantalla_completa` opcionales);
  escala global 0.85–1.35 vía `theme.fuente()`/`escalar()` —el fondo
  Canvas no escala (safe area)—. Scrollbars: siempre `CyberScrollbar`
  (Canvas en `tk/scrollbar.py`), sin `tk.Scrollbar` ni `bind_all`;
  thumb oculto cuando todo el contenido cabe. Vista de módulo: barra de
  fases Setup/Simular/Defensa/Clean con estado/riesgo/acciones (Guía en
  drawer lateral); combate con presupuesto de acciones y telemetría;
  Clean real (`lab_setup --clean`) que sin defensa previa deja residuos y
  suma `penalizacion` CIS al progreso v1. Sidebar: acordeón por mundo
  (un grupo abierto, sin scroll interno) + único indicador de jefe activo.
  Ajustes = modal único paginado (Preferencias | Laboratorio) desde
  portada y sidebar; sin DLC (ningún módulo bloqueado).
- **Tema** `red_neon`: constantes/hex en `app/adaptadores/tk/theme.py`,
  nombres estables (vistas y tests dependen).
- **Diagramas:** nada de bloques mermaid inline en READMEs. Fuente `.dot`
  (Graphviz) + SVG vectorial versionados junto al doc. `generar_diagramas.py`
  sin args re-renderiza los SVG con `dot -Tsvg` desde el `.dot` (manual,
  requiere Graphviz); `--check` valida fuentes + SVG sin necesitar `dot`.
  Diagrama en un módulo nuevo = registrar su slug en
  `_MODULOS_CON_DIAGRAMA`/`PLAN` del script, o `--check` lo marca sin registrar.
- **Wiki:** vive en la GitHub Wiki (`easml-framework.wiki`), no en este repo;
  enlaza a `modulos/*/README.md` con URLs blob absolutas (no duplicar);
  requisitos/trazabilidad en `docs/REQUISITOS.md`.

## Convenciones

- Código y documentación en **español**. Commits convencionales (`feat:`,
  `fix:`, …) en español.
- Módulo nuevo = carpeta + 3 archivos + entrada en `data/catalogo.json`;
  seguir [Nuevo-Modulo](https://github.com/DDoZl/easml-framework/wiki/Nuevo-Modulo) en la GitHub Wiki. Sin dependencias entre módulos.
- Trabajo solo, **trunk-based en `main`**: trabajar ahí directo, sin crear
  ramas `feature/*`/`develop` para trabajo nuevo. Verificar la suite antes de
  commit/tag. Tag anotado `v*` dispara `release.yml` (pre-release si contiene
  `-alpha`/`-beta` o termina en `B`). Ojo: `ci.yml`/`security.yml` aún
  disparan ante push/PR a `develop` (existe una rama remota divergida), pero
  ese no es el flujo de trabajo.
- **Nueva funcionalidad creativa: primero en Python**, detrás de un puerto.
  Extraer a TS/Rust/otro solo tras estabilizar, con motivo registrado y
  pasando las fixtures de `contracts/v1/`; jamás importar código entre
  lenguajes (solo datos/procesos/JSON).
- Requisitos: **Python 3.10+**, única dependencia de runtime **Pillow**
  (`pip install -r requirements.txt`; pre-render del fondo de portada);
  Tk = stdlib (en Linux, el paquete `tk` del sistema). Empaquetar:
  `scripts/build.py`.
- **Build Linux baseline:** los runners nuevos compilan con AVX y el binario
  muere con SIGILL en CPUs sin AVX (N4100); por eso `release.yml` buildea
  Linux en `ubuntu-22.04` con el python3 del sistema (sin `setup-python`,
  cuyo CPython trae AVX). No «modernizar» ese runner sin verificar el binario
  en CPU sin AVX. La imagen dev (`Dockerfile`, Debian bookworm) da el mismo
  baseline para builds/tests reproducibles desde cualquier host.

## Assets

- `assets/modulos/{slug}.png` (+`_sombra` para jefes) versionados, 128×128
  RGBA; regenerar chibis con `scripts/generar_chibis.py` (Pillow, manual).
  Ojo: `FICHA` en ese script está hardcodeada por slug (mundo/era): módulo
  nuevo requiere entrada ahí para que se genere su chibi.
