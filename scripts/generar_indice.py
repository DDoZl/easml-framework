#!/usr/bin/env python3
"""Valida la sincronía del catálogo con el disco (sin generar artefactos).

Nombre histórico: antes generaba la wiki Astro en `web/`; la documentación
ahora vive en la GitHub Wiki + `modulos/*/README.md`, así que este
script solo verifica consistencia (es lo que corre la CI):

- `data/catalogo.json` carga y valida (contrato v1).
- Cada módulo del catálogo tiene script, defensa y README en disco.
- No hay carpetas huérfanas en `modulos/` fuera del catálogo.
- Diagramas: delega en `scripts/generar_diagramas.py --check` si se pide
  vía CI aparte; aquí se exige que ningún README conserve bloques mermaid.

Uso:
    python scripts/generar_indice.py --check        # valida (CI)
    python scripts/generar_indice.py --check-links  # refs HTTP vivas (manual, con red)
    python scripts/generar_indice.py --help
"""

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

DIR_MODULOS = os.path.join(RAIZ, "modulos")


def construir_entradas():
    from app.adaptadores.catalogo_json import cargar_catalogo
    return cargar_catalogo().modulos


def validar(modulos) -> list[str]:
    errores = []
    for m in modulos:
        dir_mod = os.path.join(DIR_MODULOS, m.slug)
        for campo, ruta in (
            ("script", os.path.join(dir_mod, m.script)),
            ("defensa", os.path.join(dir_mod, m.defensa)),
            ("README.md", os.path.join(dir_mod, "README.md")),
        ):
            if not os.path.isfile(ruta):
                errores.append(f"modulos/{m.slug}/: falta {campo} ({os.path.basename(ruta)})")
        for campo, valor in (("num", m.num), ("cia", m.cia), ("cis", m.cis), ("url", m.url)):
            if not valor:
                errores.append(f"modulos/{m.slug}: campo '{campo}' vacío en data/catalogo.json")
        readme = os.path.join(dir_mod, "README.md")
        if os.path.isfile(readme):
            with open(readme, encoding="utf-8") as f:
                if "```mermaid" in f.read():
                    errores.append(
                        f"modulos/{m.slug}/README.md: bloque mermaid sin convertir a SVG "
                        "(scripts/generar_diagramas.py)")
    conocidos = {m.slug for m in modulos}
    for nombre in sorted(os.listdir(DIR_MODULOS)):
        dir_mod = os.path.join(DIR_MODULOS, nombre)
        if not os.path.isdir(dir_mod) or nombre == "common":
            continue
        if nombre not in conocidos:
            errores.append(f"modulos/{nombre}/ existe pero no está en data/catalogo.json")
    if not os.path.isfile(os.path.join(RAIZ, "README.md")):
        errores.append("README.md raíz no existe")
    # Diagramas de la raíz: sin mermaid y con fuente .dot + SVG presentes.
    with open(os.path.join(RAIZ, "README.md"), encoding="utf-8") as f:
        if "```mermaid" in f.read():
            errores.append("README.md raíz: bloque mermaid sin convertir a SVG")
    for nombre in ("arquitectura", "flujo-ejecucion", "principios-diseno"):
        for ext in (".dot", ".svg"):
            if not os.path.isfile(os.path.join(RAIZ, "img", nombre + ext)):
                errores.append(f"img/{nombre}{ext} no existe")
    return errores


def verificar_links(modulos, timeout: int = 15) -> list[str]:
    """Cada URL de referencia responde 2xx/3xx. Manual, con red (no CI push)."""
    import urllib.error
    import urllib.parse
    import urllib.request

    fallos = []
    for m in modulos:
        url = m.url
        if urllib.parse.urlsplit(url).scheme.lower() not in ("http", "https"):
            fallos.append(f"{m.slug}: esquema no permitido en {url}")
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "EASML-check/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310
                codigo = resp.status
        except urllib.error.HTTPError as err:
            codigo = err.code
        except Exception as err:  # noqa: BLE001 - cualquier fallo de red cuenta
            fallos.append(f"{m.slug}: {url} -> {err}")
            continue
        print(f"  [{codigo}] {m.slug}: {url}")
        if codigo >= 400:
            fallos.append(f"{m.slug}: {url} -> HTTP {codigo}")
    return fallos


def main(argv: list[str]) -> int:
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    modulos = construir_entradas()
    if "--check-links" in argv:
        fallos = verificar_links(modulos)
        if fallos:
            print("[CHECK-LINKS] links rotos:")
            for f in fallos:
                print(f"  [!] {f}")
            return 1
        print(f"[CHECK-LINKS] OK: {len(modulos)} referencias vivas.")
        return 0
    errores = validar(modulos)
    if "--check" in argv or not argv:
        if errores:
            print("[CHECK] inconsistencias detectadas:")
            for err in errores:
                print(f"  [!] {err}")
            return 1
        print(f"[CHECK] OK: {len(modulos)} módulos sincronizados "
              "(catálogo ↔ disco ↔ diagramas).")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
