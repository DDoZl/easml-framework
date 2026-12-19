"""Punto de entrada de la aplicación: `python -m app`.

Uso:
    python -m app            # abre la ventana Tkinter
    python -m app --help     # ayuda (sin abrir ventana ni importar Tk)
    python -m app --clean    # limpia la arena del laboratorio (sin progreso)
"""

import os
import sys

_DIR_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _DIR_RAIZ not in sys.path:
    sys.path.insert(0, _DIR_RAIZ)


def ayuda() -> None:
    print(__doc__)


def main(argv: list[str]) -> int:
    if "--help" in argv or "-h" in argv:
        ayuda()
        return 0
    if "--clean" in argv:
        if getattr(sys, "frozen", False):
            from app.adaptadores.disco import LabDisco
            LabDisco().limpiar()
            print("[OK] Arena limpia.")
            return 0
        import subprocess
        proc = subprocess.run(
            [sys.executable, os.path.join(_DIR_RAIZ, "core", "lab_setup.py"),
             "--clean"],
            cwd=_DIR_RAIZ,
        )
        return proc.returncode
    from app.adaptadores.tk.main import lanzar
    lanzar()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
