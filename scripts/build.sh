#!/usr/bin/env bash
# Empaqueta la GUI Tkinter local (reproducible). Canónico: release.yml en CI.
# Requiere: Python 3.10+ con tkinter; instala requirements.txt + PyInstaller.
set -euo pipefail
cd "$(dirname "$0")/.."
pip install -r requirements.txt pyinstaller
python3 scripts/build.py "${1:-1.0.0.0}"
