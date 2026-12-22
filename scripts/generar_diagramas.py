#!/usr/bin/env python3
"""Genera los SVG de los diagramas Graphviz de los README (manual).

Cada diagrama vive como fuente `.dot` (Graphviz) junto a su SVG vectorial
versionado en `img/`. Los README solo embeben `![...](img/...svg)`, que
GitHub y la wiki renderizan nítidos a cualquier resolución sin JavaScript.

Uso:
    python scripts/generar_diagramas.py            # regenera todo con `dot -Tsvg`
    python scripts/generar_diagramas.py --check    # verifica (CI): sin bloques mermaid en READMEs y fuentes `.dot` + SVG presentes
    python scripts/generar_diagramas.py --help

Requiere (solo para regenerar): `dot` (Graphviz) en PATH. --check no lo necesita.
"""

import os
import re
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOQUE_RE = re.compile(r"```mermaid\n(.*?)\n```", re.S)

# Módulos cuyo README tenía bloque mermaid (el resto no lleva diagrama).
_MODULOS_CON_DIAGRAMA = ("backdoor", "cryptominer", "dns_tunneling",
                         "supply_chain", "trojan", "worm")

# (readme, nombres para cada diagrama en orden, carpeta img, alt)
PLAN = [
    ("README.md", ["arquitectura", "flujo-ejecucion", "principios-diseno"],
     "img", "Diagrama"),
] + [
    (os.path.join("modulos", slug, "README.md"), ["diagrama"],
     os.path.join("modulos", slug, "img"), f"Diagrama de amenaza y defensa de {slug}")
    for slug in _MODULOS_CON_DIAGRAMA
]


def _bloques(ruta: str) -> list[str]:
    with open(ruta, encoding="utf-8") as f:
        return BLOQUE_RE.findall(f.read())


def _destinos(plan) -> list[tuple[str, str, str, str]]:
    """(readme_abs, nombre, dir_img_abs, alt) por diagrama esperado."""
    readme_rel, nombres, dir_rel, alt = plan
    salida = []
    for nombre in nombres:
        salida.append((os.path.join(RAIZ, readme_rel), nombre,
                       os.path.join(RAIZ, dir_rel), alt))
    return salida


def verificar() -> int:
    errores = []
    for plan in PLAN:
        readme_abs, _nombres, _dir, _alt = plan
        if not os.path.isfile(readme_abs):
            continue
        if _bloques(readme_abs):
            errores.append(f"{os.path.relpath(readme_abs, RAIZ)}: aún contiene bloques mermaid")
        for _r, nombre, dir_img, _a in _destinos(plan):
            for ext in (".dot", ".svg"):
                ruta = os.path.join(dir_img, nombre + ext)
                if not os.path.isfile(ruta):
                    errores.append(f"falta {os.path.relpath(ruta, RAIZ)}")
    # Ningún otro README debe tener bloques mermaid sin registrar.
    for dirpath, dirs, archivos in os.walk(RAIZ):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "lab_data")]
        for arch in archivos:
            if arch.endswith(".md"):
                ruta = os.path.join(dirpath, arch)
                plan = None
                for p in PLAN:
                    if os.path.abspath(os.path.join(RAIZ, p[0])) == ruta:
                        plan = p
                        break
                if plan is None and _bloques(ruta):
                    errores.append(f"{os.path.relpath(ruta, RAIZ)}: bloque mermaid sin registrar en PLAN")
    if errores:
        print("[ERROR] diagramas:")
        for e in errores:
            print(f"  - {e}")
        return 1
    print("[OK] Sin bloques mermaid en READMEs; SVG + fuentes .dot presentes.")
    return 0


def generar() -> int:
    if not shutil.which("dot"):
        print("[ERROR] falta `dot` (Graphviz) en PATH", file=sys.stderr)
        return 2
    for plan in PLAN:
        readme_rel, _nombres, _dir_rel, _alt = plan
        if not os.path.isfile(os.path.join(RAIZ, readme_rel)):
            continue
        for _r, nombre, dir_img, _a in _destinos(plan):
            ruta_dot = os.path.join(dir_img, nombre + ".dot")
            ruta_svg = os.path.join(dir_img, nombre + ".svg")
            if not os.path.isfile(ruta_dot):
                print(f"[ERROR] falta fuente {os.path.relpath(ruta_dot, RAIZ)}",
                      file=sys.stderr)
                return 2
            res = subprocess.run(
                ["dot", "-Tsvg", ruta_dot, "-o", ruta_svg],
                capture_output=True, text=True)
            if res.returncode != 0:
                print(f"[ERROR] dot falló en {ruta_dot}:\n{res.stderr}", file=sys.stderr)
                return 2
            print(f"[OK] {os.path.relpath(ruta_svg, RAIZ)}")
    print("Incrusta en cada README: ![Diagrama](<ruta-relativa>.svg).")
    return 0


if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        sys.exit(0)
    if "--check" in sys.argv:
        sys.exit(verificar())
    sys.exit(generar())
