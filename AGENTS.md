# AGENTS.md

Laboratorio educativo de malware: 14 módulos independientes (simulación +
defensa + README) en Python, GUI **Tkinter** (solo stdlib) lanzada con
`python -m app`, la documentación vive en la [GitHub Wiki](https://github.com/DDoZl/easml-framework/wiki). Repo políglota a futuro: Python es
la incubadora de funcionalidades nuevas; TS/Rust/etc. entran por los puertos
de `contracts/v1/` solo con motivo (UI, memoria/seguridad, rendimiento).

## Comandos

```bash
python -m app                          # GUI Tkinter (sin display: xvfb-run en CI Linux)
python -m app --help|--clean           # sin importar Tk; --clean no borra el progreso
python core/lab_setup.py [--clean|--status]   # arena: 12 archivos en directorio_pruebas/
python -m unittest discover tests      # unittest, NO pytest, sin conteo fijo
python -m unittest tests.test_tk       # ejecutor/tema/quiz sin display; widgets se saltean sin DISPLAY
ruff check app core modulos/common scripts tests   # gate fase 1 (pyproject): solo E9,F821,F822
python scripts/generar_indice.py --check         # catálogo ↔ disco ↔ diagramas (CI)
python scripts/generar_indice.py --check-links   # refs HTTP vivas (manual, con red)
python scripts/generar_diagramas.py --check      # sin mermaid en READMEs, JPG+fuente presentes
python scripts/build.py [version]      # PyInstaller local; canónico: tag v* → release.yml
bandit -r app core modulos/common scripts tests -ll   # CI security; la simulación se excluye a propósito
docker build -t easml-dev .                            # imagen dev reproducible (Debian baseline)
docker run --rm easml-dev xvfb-run -a python -m unittest discover tests
```

QA antes de cerrar un cambio (espeja CI): `unittest discover` → `ruff check …` →
`generar_indice.py --check` → `generar_diagramas.py --check`.

## Arquitectura

- **`contracts/v1/` es la frontera entre lenguajes:** schemas de catálogo/
  progreso/eventos, `protocolo-scripts.md` (`lab-script-v1`) y fixtures.
  La fuente de datos es **`data/catalogo.json`** (explícito: slug, script,
  defensa literal, CIA/CIS, URL, metadatos de juego, `runtime`, `protocolo`).
  No derivar nombres de archivos ni duplicar el catálogo en código/tests:
  `tests/test_smoke.py` lo deriva de ahí.
- **`app/` es el paquete de la aplicación**, en capas:
  - `dominio/` puro (sin Tk/disco/procesos): `catalogo.py`, `progreso.py`
    (reglas + estado tipado), `combate.py` (salud inyectada), `quiz.py`.
  - `aplicacion/` — `puertos.py` (Protocols + `Evento` serializable) y
    `servicios.py` (casos de uso que orquestan los puertos).
  - `adaptadores/` — `disco.py` (rutas/`lab_setup`/progreso JSON v1),
    `proceso.py` (subprocess en dev, `runpy` en congelado; eventos
    `linea|fin|error`), `catalogo_json.py` y `tk/` (GUI desechable: tema,
    vistas, diálogo quiz, ventana). `tk/` no contiene reglas de negocio.
- **`core/`**: `lab_setup.py` (único generador de la arena; su
  `GENERATOR_MAP` lo reutiliza el adaptador de disco) y `base_module.py`
  (ABCs `BaseThreat`/`BaseDefense`; hoy solo ransomware y wiper las usan).
- **`modulos/` NO es paquete.** Cada script es autónomo y ejecutable por ruta:
  `sys.path.insert(0, _DIR_RAIZ)` (3 niveles) e importa `modulos.common.*`.
  No existe `core/common.py` ni `gui/` ni `web/` (retirados: no resucitar).
  Módulo = carpeta **sin prefijo numérico** + `{slug}.py` + defensa con nombre
  propio + `README.md`. El número vive en `data/catalogo.json`, no en disco.
- **`modulos/common/`**: `paths.py` (única fuente de rutas: independiente del
  cwd, `EASML_HOME` redirige en tests, congelado ≠ dev), `salida.py`,
  `archivos.py`, `generators.py`, `runtime.py` (protocolo de scripts:
  `--help/--clean`, códigos, `EASML_RITMO=0` para tests). `utils.py` es la
  **fachada compatible** que re-exporta los nombres históricos (`LOG_LINES`,
  `log`, `banner`, `write_log`, …) — los 28 scripts importan desde ahí.
  La migración al runtime es gradual: pilotos ransomware/keylogger; el resto
  conserva su `main()` propio hasta tocarlo.

## Invariantes que no se rompen

- **Confinamiento:** todo escribe solo en `directorio_pruebas/` y
  `lab_data/`. Nada de payloads reales ni red externa. Toda acción
  destructiva es reversible con `--clean`, y `--clean` **nunca** borra
  `lab_data/progreso.json` (schema v1) ni artefactos de otros módulos.
- **Logs siempre** en `lab_data/logs/{basename}.log` vía `write_log`.
- **Congelado (PyInstaller):** recursos en `_MEIPASS` (solo lectura:
  `modulos/`, `assets/`, `core/`, `data/`), escribible junto al ejecutable;
  los scripts corren en-proceso con `runpy` y `sys.exit` no mata la GUI.
  Cero rutas relativas al repo fuera de `paths.py`.
- **Tk**: nunca tocar widgets desde hilos; los eventos del ejecutor vuelven
  por `queue` + `after()`. Guía = `Listbox` de secciones + `Text` nativo
  (sin motor Markdown; `PhotoImage` no lee JPG, van como marcador).
- **Tema** `red_neon`: constantes/hex en `app/adaptadores/tk/theme.py`,
  nombres estables (vistas y tests dependen).
- **Diagramas:** nada de bloques ` ```mermaid ` en READMEs. Fuente `.mmd` +
  JPG versionados junto al doc; regenerar con
  `python scripts/generar_diagramas.py` (requiere `mmdc` + Pillow, manual).
- **Wiki:** vive en la GitHub Wiki (`easml-framework.wiki`), no en este repo;
  enlaza a `modulos/*/README.md` con URLs blob absolutas (no duplicar);
  requisitos/trazabilidad en `docs/REQUISITOS.md`.

## Convenciones

- Código y documentación en **español**. Commits convencionales (`feat:`,
  `fix:`, …) en español.
- Módulo nuevo = carpeta + 3 archivos + entrada en `data/catalogo.json`;
  seguir [Nuevo-Modulo](https://github.com/DDoZl/easml-framework/wiki/Nuevo-Modulo) en la GitHub Wiki. Sin dependencias entre módulos.
- Trabajo solo, **trunk-based en `main`**: sin ramas develop/feature.
  Verificar la suite antes de commit/tag. Tag anotado `v*` dispara
  `release.yml` (pre-release si lleva `-alpha`/`-beta`).
- **Nueva funcionalidad creativa: primero en Python**, detrás de un puerto.
  Extraer a TS/Rust/otro solo tras estabilizar, con motivo registrado y
  pasando las fixtures de `contracts/v1/`; jamás importar código entre
  lenguajes (solo datos/procesos/JSON).
- Requisitos: **Python 3.10+ sin dependencias de runtime** (Tk = stdlib; en
  Linux el paquete `tk` del sistema). Empaquetar: `scripts/build.py`.
- **Build Linux baseline:** los runners nuevos compilan con AVX y el binario
  muere con SIGILL en CPUs sin AVX (N4100); por eso CI usa ubuntu-22.04 y
  existe la imagen dev (`Dockerfile`, Debian bookworm) para builds/tests
  reproducibles desde cualquier host.

## Assets

- `assets/modulos/{slug}.png` (+`_sombra` para jefes) versionados; regenerar
  chibis con `scripts/generar_chibis.py` (Pillow, manual).
