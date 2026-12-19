"""Carga `data/catalogo.json` (contrato v1) → `app.dominio.catalogo.Catalogo`.

Validación estructural ligera y sin dependencias: campos requeridos, slugs
y `num` únicos. La validación formal del schema vive en
`contracts/v1/catalogo.schema.json`.
"""

import json
import os

from app.dominio.catalogo import Catalogo, Modulo

_RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def ruta_catalogo() -> str:
    try:
        from modulos.common.paths import base_recursos
        base = base_recursos()
    except Exception:  # noqa: BLE001 - fallback a la raíz del repo
        base = _RAIZ
    return os.path.join(base, "data", "catalogo.json")


def cargar_catalogo(ruta: str | None = None) -> Catalogo:
    with open(ruta or ruta_catalogo(), "r", encoding="utf-8") as f:
        data = json.load(f)
    if data.get("version") != 1:
        raise ValueError(f"catalogo.json: versión no soportada: {data.get('version')!r}")
    modulos: list[Modulo] = []
    vistos_slug: set[str] = set()
    vistos_num: set[str] = set()
    for raw in data.get("modulos", []):
        m = Modulo(**raw)
        if m.slug in vistos_slug or m.num in vistos_num:
            raise ValueError(f"catalogo.json: slug/num duplicado: {m.slug}/{m.num}")
        vistos_slug.add(m.slug)
        vistos_num.add(m.num)
        modulos.append(m)
    if not modulos:
        raise ValueError("catalogo.json: sin módulos")
    return Catalogo(modulos)
