"""
Lanzador de las APIs simuladas - una por módulo del catálogo.

Lee data/catalogo.json y arranca un servidor HTTP independiente por
módulo, cada uno en su propio puerto de localhost:

    puerto = 8001 + índice en el catálogo   (8001 … 8014)

Cada servidor expone su propio /openapi.json (Swagger UI desde el
frontend) y el contrato /api/v1/{status,simulate,defense,cleanup}.
Todo es simulado: sin red externa, sin payloads reales.

Uso:
    python api_servers/modulos_api.py
"""

import json
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from modulo_api_base import crear_servidor

RAIZ = Path(__file__).resolve().parent.parent
CATALOGO_JSON = RAIZ / "data" / "catalogo.json"
PUERTO_BASE = 8000  # primer módulo: 8001


def leer_modulos():
    with open(CATALOGO_JSON, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("modulos", [])


def nombre_visible(mod):
    alias = mod.get("alias")
    base = mod.get("slug", "modulo").replace("_", " ").title()
    return f"{base} ({alias})" if alias else base


def main():
    modulos = leer_modulos()
    if not modulos:
        print("No hay módulos en data/catalogo.json", file=sys.stderr)
        return 1

    servidores = []
    print("EASML Framework - APIs simuladas por módulo\n")

    for i, mod in enumerate(modulos):
        slug = mod.get("slug", f"modulo-{i}")
        puerto = PUERTO_BASE + i + 1
        try:
            servidor = crear_servidor(slug, nombre_visible(mod), puerto)
        except OSError as exc:
            print(f"  [{slug}] no se pudo abrir port {puerto}: {exc}", file=sys.stderr)
            continue

        hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
        hilo.start()
        servidores.append(servidor)
        print(f"  [{slug:<14}] http://localhost:{puerto}  (OpenAPI: /openapi.json)")

    if not servidores:
        print("\nNingún servidor pudo arrancar", file=sys.stderr)
        return 1

    print(f"\n{len(servidores)} APIs activas. Ctrl+C para detener.\n")

    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nDeteniendo APIs…")
    finally:
        for servidor in servidores:
            servidor.shutdown()
            servidor.server_close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
