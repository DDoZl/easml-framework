"""Operaciones de archivos del laboratorio (extraído de utils.py)."""

import hashlib
import os

from .paths import resolve_lab_paths


def traverse_lab_files(directory=None):
    """Retorna una lista ordenada de archivos del directorio objetivo, omitiendo inicializadores."""
    if directory is None:
        directory = resolve_lab_paths()['lab_dir']
    if not os.path.isdir(directory):
        return []
    files = []
    for entry in sorted(os.listdir(directory)):
        path = os.path.join(directory, entry)
        if os.path.isfile(path) and entry != '__init__.py':
            files.append(path)
    return files


def hash_file(path):
    """Calcula el hash SHA-256 de un archivo para auditorías de integridad."""
    h = hashlib.sha256()
    try:
        with open(path, 'rb') as handle:
            for chunk in iter(lambda: handle.read(4096), b''):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None


def read_file(path):
    """Lee el contenido binario crudo de un archivo de forma segura."""
    try:
        with open(path, 'rb') as handle:
            return handle.read()
    except Exception:
        return None


def is_lab_ready():
    """Comprueba si los tres archivos esenciales del laboratorio base existen."""
    lab_dir = resolve_lab_paths()['lab_dir']
    required = ['documento.txt', 'script.py', 'imagen.png']
    return all(os.path.exists(os.path.join(lab_dir, name)) for name in required)
