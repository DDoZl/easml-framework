#!/usr/bin/env python3
"""Genera los JPG de los diagramas Mermaid de los README (manual).

Extrae cada bloque ```mermaid a su fuente `.mmd` junto al JPG destino,
renderiza con `mmdc` (mermaid-cli) a PNG temporal y convierte a JPG con
Pillow. Los JPG y las fuentes `.mmd` se versionan; los README solo embeben
`![...](img/...jpg)`, que GitHub y la wiki renderizan sin JavaScript.

Uso:
    python scripts/generar_diagramas.py            # regenera todo
    python scripts/generar_diagramas.py --check    # solo verifica (CI): sin bloques mermaid en READMEs y JPG+fuente presentes
    python scripts/generar_diagramas.py --help

Requiere (solo para regenerar): `mmdc` en PATH y Pillow. --check no los necesita.
"""

import os
import re
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOQUE_RE = re.compile(r"```mermaid\n(.*?)\n```", re.S)

# Módulos cuyo README tenía bloque mermaid (el resto no lleva diagrama).
_MODULOS_CON_DIAGRAMA = ("backdoor", "cryptominer", "dns_tunneling",
                         "supply_chain", "trojan", "worm")

# (readme, nombres para cada bloque en orden de aparición, carpeta img, alt)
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
    """(readme_abs, nombre, dir_img_abs, alt) por bloque esperado."""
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
            for ext in (".mmd", ".jpg"):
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
    print("[OK] Sin bloques mermaid en READMEs; JPG + fuentes .mmd presentes.")
    return 0


def generar() -> int:
    try:
        import shutil
        if not shutil.which("mmdc"):
            print("[ERROR] falta `mmdc` (mermaid-cli) en PATH", file=sys.stderr)
            return 2
        from PIL import Image
    except ImportError:
        print("[ERROR] falta Pillow: pip install pillow", file=sys.stderr)
        return 2

    for plan in PLAN:
        readme_rel, _nombres, _dir_rel, _alt = plan
        readme_abs = os.path.join(RAIZ, readme_rel)
        if not os.path.isfile(readme_abs):
            continue
        bloques = _bloques(readme_abs)
        destinos = _destinos(plan)
        if len(bloques) > len(destinos):
            print(f"[ERROR] {readme_rel}: {len(bloques)} bloques > {len(destinos)} nombres en PLAN",
                  file=sys.stderr)
            return 2
        for falta, (_r, nombre, dir_img, _a) in enumerate(destinos):
            os.makedirs(dir_img, exist_ok=True)
            ruta_mmd = os.path.join(dir_img, nombre + ".mmd")
            ruta_jpg = os.path.join(dir_img, nombre + ".jpg")
            # Con bloque en el README se extrae la fuente; sin bloque (ya
            # migrado a JPG) se re-renderiza desde la fuente .mmd existente.
            if falta < len(bloques):
                with open(ruta_mmd, "w", encoding="utf-8") as f:
                    f.write(bloques[falta].strip() + "\n")
            elif not os.path.isfile(ruta_mmd):
                print(f"[ERROR] falta fuente {ruta_mmd} y el README no tiene bloque",
                      file=sys.stderr)
                return 2
            with tempfile.TemporaryDirectory() as tmp:
                ruta_png = os.path.join(tmp, nombre + ".png")
                res = subprocess.run(
                    ["mmdc", "-i", ruta_mmd, "-o", ruta_png, "-b", "white"],
                    capture_output=True, text=True)
                if res.returncode != 0:
                    print(f"[ERROR] mmdc falló en {ruta_mmd}:\n{res.stderr}", file=sys.stderr)
                    return 2
                img = Image.open(ruta_png).convert("RGB")
                if img.width > 1600:
                    img = img.resize((1600, round(img.height * 1600 / img.width)))
                img.save(ruta_jpg, quality=88)
            print(f"[OK] {os.path.relpath(ruta_jpg, RAIZ)}")
    print("Pega en cada README: ![Diagrama](<ruta-relativa>.jpg) exige correr esto "
          "y reemplazar el bloque; usa --check para verificar el resultado.")
    return 0


def reemplazar_bloques() -> int:
    """Reemplaza los bloques mermaid por su imagen JPG (tras generar())."""
    for plan in PLAN:
        readme_rel, _n, _d, _a = plan
        readme_abs = os.path.join(RAIZ, readme_rel)
        if not os.path.isfile(readme_abs):
            continue
        with open(readme_abs, encoding="utf-8") as f:
            texto = f.read()
        bloques = BLOQUE_RE.findall(texto)
        destinos = _destinos(plan)
        for bloque, (_r, nombre, dir_img, alt) in zip(bloques, destinos):
            rel_img = os.path.relpath(os.path.join(dir_img, nombre + ".jpg"),
                                      os.path.dirname(readme_abs))
            texto = texto.replace(f"```mermaid\n{bloque}\n```",
                                  f"![{alt}]({rel_img})", 1)
        with open(readme_abs, "w", encoding="utf-8") as f:
            f.write(texto)
        if bloques:
            print(f"[OK] {readme_rel}: {len(bloques)} bloque(s) -> JPG")
    return verificar()


if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        sys.exit(0)
    if "--check" in sys.argv:
        sys.exit(verificar())
    if "--aplicar" in sys.argv:
        sys.exit(generar() or reemplazar_bloques())
    sys.exit(generar())
