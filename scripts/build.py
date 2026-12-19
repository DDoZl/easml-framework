#!/usr/bin/env python3
"""Empaqueta la GUI Tkinter con PyInstaller (local; canónico: release.yml).

Uso:
    python scripts/build.py [version]     # version solo informativa (defecto 1.0.0.0)

Requiere: Python 3.10+ con tkinter, `pip install pyinstaller`.
Salida: `dist/EASML/` (en Windows `dist/EASML/EASML.exe`).
Los datos (`assets/`, `modulos/`, `core/`, `data/`) viajan como --add-data:
en congelado quedan en `_MEIPASS` y `modulos.common.paths` ya los resuelve.
"""

import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(argv: list[str]) -> int:
    version = argv[0] if argv else "1.0.0.0"
    sep = os.pathsep  # ':' en POSIX, ';' en Windows — así lo exige PyInstaller
    add_data = []
    for nombre in ("assets", "modulos", "core", "data"):
        add_data += ["--add-data", f"{os.path.join(RAIZ, nombre)}{sep}{nombre}"]
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--windowed",
        "--name", "EASML",
        "--paths", RAIZ,
        "--distpath", os.path.join(RAIZ, "dist"),
        "--workpath", os.path.join(RAIZ, "build", "pyinstaller"),
        "--specpath", os.path.join(RAIZ, "build"),
        *add_data,
        os.path.join(RAIZ, "app", "__main__.py"),
    ]
    print(f"[build] PyInstaller EASML v{version} ...")
    res = subprocess.run(cmd, cwd=RAIZ)
    if res.returncode != 0:
        return res.returncode
    exe = os.path.join(RAIZ, "dist", "EASML", "EASML.exe" if os.name == "nt" else "EASML")
    print(f"\n[OK] {exe}")
    print("  Linux:  tar -czf easml-linux.tar.gz -C dist .")
    print("  Windows/macOS: empaquetar dist/ en .zip (ver release.yml)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
