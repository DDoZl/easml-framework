"""
Lanzador de desarrollo - arranca todos los servidores a la vez.

  - Backend/frontend en http://localhost:3000
  - APIs simuladas por módulo en http://localhost:8001 … 8014

Uso:
    python scripts/dev_servers.py

Ctrl+C detiene todos los procesos.
"""

import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

SERVIDORES = [
    ("backend", [sys.executable, str(RAIZ / "backend" / "server.py")]),
    ("apis-modulos", [sys.executable, str(RAIZ / "api_servers" / "modulos_api.py")]),
]


def main():
    print("EASML Framework - servidores de desarrollo\n")
    procesos = []

    try:
        for nombre, cmd in SERVIDORES:
            proc = subprocess.Popen(cmd, cwd=RAIZ)
            procesos.append((nombre, proc))
            print(f"  [{nombre}] lanzado (pid {proc.pid})")

        print("\nFrontend: http://localhost:3000")
        print("Swagger UI: botón 'SWAGGER UI' en la vista de cada módulo (u /docs en :8001-:8014)")
        print("Ctrl+C para detener todo\n")

        for _, proc in procesos:
            proc.wait()
    except KeyboardInterrupt:
        print("\nDeteniendo servidores…")
    finally:
        for nombre, proc in procesos:
            if proc.poll() is None:
                proc.terminate()
                print(f"  [{nombre}] detenido")


if __name__ == "__main__":
    main()
