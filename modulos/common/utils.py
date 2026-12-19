"""Fachada histórica de utilidades del laboratorio.

La implementación vive en `salida.py` (consola/registro), `archivos.py`
(traverse/hash/lectura) y `paths.py` (rutas). Este módulo re-exporta los
nombres que los 28 scripts de simulación/defensa ya importan, y conserva
`cleanup`/`write_log`, que combinan salida con disco.
"""

import datetime
import glob
import os
import shutil
from typing import Iterable, Optional

from .archivos import hash_file, is_lab_ready, read_file, traverse_lab_files
from .paths import find_lab_data_dir, find_logs_dir, resolve_lab_paths
from .salida import (
    COLORS,
    LOG_LINES,
    banner,
    color,
    log,
    safe_print,
    strip_ansi,
)

__all__ = [
    "COLORS", "LOG_LINES", "banner", "cleanup", "color", "find_lab_data_dir",
    "find_lab_dir", "find_logs_dir", "hash_file", "is_lab_ready", "log",
    "read_file", "safe_print", "strip_ansi", "traverse_lab_files", "write_log",
]


def find_lab_dir(start=None):
    """Devuelve la ruta absoluta de directorio_pruebas desde la raíz del laboratorio."""
    return resolve_lab_paths(start)['lab_dir']


def cleanup(files_to_remove: Optional[Iterable[str]] = None, patterns: Optional[Iterable[str]] = None):
    """Elimina de forma segura archivos temporales, directorios o patrones del entorno.

    Guard: dentro de `patterns`, solo se borra lo que resida bajo la arena o
    `lab_data/`; un patrón fuera del laboratorio se omite (con aviso).
    """
    removed = 0
    rutas = resolve_lab_paths()
    permitidos = tuple(os.path.abspath(p) + os.sep for p in (rutas['lab_dir'], rutas['lab_data_dir']))

    def _confined(path: str) -> bool:
        return os.path.abspath(path).startswith(permitidos)

    if files_to_remove:
        for path in files_to_remove:
            if os.path.exists(path):
                try:
                    if os.path.isdir(path):
                        shutil.rmtree(path)
                    else:
                        os.remove(path)
                    safe_print(color(f"  eliminado: {path}", 'green'))
                    removed += 1
                except Exception as exc:
                    safe_print(color(f"  error al eliminar {path}: {exc}", 'red'))
    if patterns:
        for pattern in patterns:
            for path in glob.glob(pattern):
                if not _confined(path):
                    safe_print(color(f"  omitido fuera del laboratorio: {path}", 'yellow'))
                    continue
                try:
                    if os.path.isdir(path):
                        shutil.rmtree(path)
                    else:
                        os.remove(path)
                    safe_print(color(f"  eliminado: {path}", 'green'))
                    removed += 1
                except Exception:
                    pass
    return removed


def write_log(modulo_name, log_lines, filename=None):
    """
    Escribe el registro de ejecución dentro de lab_data/logs/.

    Siempre resuelve la ruta destino a lab_data/logs/ sin importar
    la ruta que se pase en 'filename'. Solo se usa el nombre base
    del archivo para determinar el nombre del log.
    """
    dir_logs = find_logs_dir()
    os.makedirs(dir_logs, exist_ok=True)

    if filename is not None:
        nombre_base = os.path.basename(filename).replace('.log', '')
    else:
        nombre_base = os.path.basename(str(modulo_name)).replace('.log', '')

    path_final_log = os.path.join(dir_logs, f"{nombre_base}.log")

    with open(path_final_log, 'w', encoding='utf-8') as handle:
        handle.write(f'=== {modulo_name.upper()} - REGISTRO ===\n')
        handle.write(f'Ejecucion: {datetime.datetime.now()}\n\n')
        for line in log_lines:
            handle.write(line + '\n')
        handle.write(f"{'='*40}\n")

    safe_print(color(f"\n  registro guardado en: {path_final_log}", 'green'))
