# Desarrollo de nuevos módulos

El framework es extensible. Python es la incubadora: toda funcionalidad nueva
nace ahí, detrás del protocolo `lab-script-v1` (`contracts/v1/protocolo-scripts.md`).

## Estructura obligatoria

Carpeta propia en `modulos/` **sin prefijo numérico** (ej. `modulos/mi_amenaza/`):

```text
modulos/<nombre>/
├── README.md        # Teoría, Tríada CIA, Controles CIS, diagrama JPG si aplica
├── <nombre>.py      # Simulación (threat)
└── <defensa>.py     # Detección + mitigación + limpieza (nombre propio por módulo)
```

Registra el módulo en `data/catalogo.json`: entrada completa y explícita
(slug en minúsculas, `script` y `defensa` literales —sin derivar nombres—,
`num`, CIA/CIS, URL de referencia, alias/era/dificultad/orden/salón de juego,
`core`, `runtime: "python"`, `protocolo: "lab-script-v1"`), ordenada por
control CIS. El smoke (`tests/test_smoke.py`) deriva su lista del catálogo:
no hay nada más que registrar en tests.

Si el README incluye un diagrama, usa Mermaid solo como fuente: genera el JPG
con `python scripts/generar_diagramas.py` (deja `img/diagrama.mmd` + `.jpg`)
y embebe la imagen; no dejes bloques ` ```mermaid ` en el README.

## Estándar de código

### 1. Confinamiento absoluto (SAFE)

- Prohibido actuar fuera de `directorio_pruebas/` y `lab_data/logs/`.
- Rutas siempre vía `modulos.common.paths` (`resolve_lab_paths`) y
  `modulos.common.utils` (`find_lab_dir`). No existe `core/common.py`.
- Cada script arranca con `sys.path.insert(0, _DIR_RAIZ)` (3 niveles).
- Sin payloads reales, sin red externa: todo simulado/localhost.

### 2. CLI obligatoria (protocolo `lab-script-v1`)

- `--help` / `-h` y `--clean`, idealmente con
  `modulos.common.runtime.main_script(ejecutar, limpiar, descripcion)`.
- Salida paso a paso, una fase por línea (la consola y los logs la consumen
  línea a línea); códigos de salida `0/1/2`.

### 3. README del módulo

1. Descripción técnica del vector a nivel SO.
2. Impacto CIA y mitigación CIS, con diagramas Mermaid como fuente del JPG.

Valida: `python scripts/generar_indice.py --check`,
`python scripts/generar_diagramas.py --check` y
`python -m unittest discover tests`.
