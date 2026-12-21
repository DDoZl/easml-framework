"""
EASML Framework - Backend de la SPA (port 3000)

Sirve el frontend vanilla JS (frontend/) y expone los datos que consume
la interfaz (calco de la GUI Tk):

    GET  /                                  -> SPA (index.html)
    GET  /api/catalogo                      -> módulos + puerto API de cada uno
    GET  /api/progreso                      -> progreso v1 (lab_data/progreso.json)
    POST /api/progreso                      -> guarda progreso v1
    POST /api/progreso/reset                -> resetea progreso
    POST /api/arena/reset                   -> core/lab_setup.py --clean
    GET  /api/modulo/<slug>/guia            -> README.md del módulo
    GET  /api/quiz/<slug>                   -> desafíos + dificultades + debilidad
    GET  /api/rutas                         -> rutas activas del laboratorio
    GET  /api/health                        -> health check

Sin dependencias externas (stdlib only). Solo lee/escribe en lab_data/
y directorio_pruebas/ (confina igual que el resto del framework).
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app.dominio.combate import DEBILIDADES  # noqa: E402
from app.dominio.quiz import (  # noqa: E402
    CONFIG_DIFICULTADES,
    DESAFIOS_POR_MODULO,
)
from modulos.common.paths import resolve_lab_paths  # noqa: E402

FRONTEND_DIR = RAIZ / "frontend"
ASSETS_DIR = RAIZ / "assets"
CATALOGO_JSON = RAIZ / "data" / "catalogo.json"
PUERTO_API_MODULO = 8000  # base: primer módulo expone en 8001

DEFAULT_PROGRESO = {
    "version": 1,
    "escenas": {},
    "minijefe": {},
    "megajefe": {},
    "sombra": [],
    "panteon": {},
    "dlc": False,
    "anim": True,
    "sonido": True,
    "ui_scale": 1.0,
    "pantalla_completa": False,
    "penalizacion": 0,
}

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".wav": "audio/wav",
    ".woff2": "font/woff2",
}


# ── Datos ────────────────────────────────────────────────────────────────────

def _rutas_lab():
    try:
        return resolve_lab_paths()
    except Exception:  # pragma: no cover - defensivo
        return None


def _ruta_progreso() -> Path:
    rutas = _rutas_lab()
    if rutas is not None:
        return Path(rutas["lab_data_dir"]) / "progreso.json"
    return RAIZ / "lab_data" / "progreso.json"


def leer_progreso() -> dict:
    ruta = _ruta_progreso()
    try:
        with open(ruta, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return {**DEFAULT_PROGRESO, **data}
    except (OSError, json.JSONDecodeError):
        pass
    return dict(DEFAULT_PROGRESO)


def guardar_progreso(data: dict) -> None:
    ruta = _ruta_progreso()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.replace(ruta)


def reset_progreso() -> None:
    ruta = _ruta_progreso()
    try:
        if ruta.is_file():
            ruta.unlink()
    except OSError:
        pass


def _existe(ruta: Path) -> bool:
    return ruta.is_file()


def cargar_catalogo() -> list[dict]:
    """Catálogo completo + puerto de API por módulo + flags de recursos."""
    try:
        with open(CATALOGO_JSON, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[catalogo] error leyendo {CATALOGO_JSON}: {exc}", file=sys.stderr)
        return []

    modulos = data.get("modulos", data if isinstance(data, list) else [])
    salida = []
    for i, mod in enumerate(modulos):
        slug = mod.get("slug", f"modulo-{i}")
        base = RAIZ / "modulos" / slug
        salida.append({
            "num": mod.get("num", ""),
            "slug": slug,
            "script": mod.get("script", ""),
            "defensa": mod.get("defensa", ""),
            "defensa_nombre": mod.get("defensa_nombre", ""),
            "cia": mod.get("cia", ""),
            "cis": mod.get("cis", ""),
            "url": mod.get("url", ""),
            "alias": mod.get("alias", ""),
            "era": mod.get("era", ""),
            "dificultad": mod.get("dificultad", 1),
            "orden": mod.get("orden", 0),
            "salon": mod.get("salon", ""),
            "core": mod.get("core", False),
            "runtime": mod.get("runtime", "python"),
            "protocolo": mod.get("protocolo", "lab-script-v1"),
            "port": PUERTO_API_MODULO + i + 1,
            "quiz": slug in DESAFIOS_POR_MODULO,
            "existe": {
                "script": _existe(base / mod.get("script", "__none__")),
                "defensa": _existe(base / mod.get("defensa", "__none__")),
                "guia": _existe(base / "README.md"),
            },
        })
    return salida


def leer_guia(slug: str) -> str | None:
    if not slug or "/" in slug or "\\" in slug or ".." in slug:
        return None
    ruta = RAIZ / "modulos" / slug / "README.md"
    if not ruta.is_file():
        return None
    return ruta.read_text(encoding="utf-8")


def datos_quiz(slug: str) -> dict:
    import dataclasses

    desafios = DESAFIOS_POR_MODULO.get(slug, [])
    return {
        "slug": slug,
        "desafios": [dataclasses.asdict(d) for d in desafios],
        "dificultades": CONFIG_DIFICULTADES,
        "debilidad": DEBILIDADES.get(slug, "Observa la arena y deduce."),
    }


def rutas_activas() -> dict:
    rutas = _rutas_lab()
    if rutas is None:
        return {}
    return {
        "lab_dir": str(rutas["lab_dir"]),
        "logs_dir": str(rutas["logs_dir"]),
        "samples_dir": str(rutas["samples_dir"]),
    }


def reset_arena() -> list[str]:
    """Ejecuta core/lab_setup.py --clean y devuelve las líneas de salida."""
    try:
        proc = subprocess.run(
            [sys.executable, str(RAIZ / "core" / "lab_setup.py"), "--clean"],
            cwd=str(RAIZ),
            capture_output=True,
            text=True,
            timeout=120,
        )
        lineas = (proc.stdout or "").splitlines()
        lineas += [l for l in (proc.stderr or "").splitlines() if l.strip()]
        return [l for l in lineas if l.strip()]
    except (OSError, subprocess.SubprocessError) as exc:
        return [f"[ERROR] reset arena: {exc}"]


# ── HTTP ─────────────────────────────────────────────────────────────────────

class Handler(BaseHTTPRequestHandler):
    server_version = "EASMLBackend/1.0"

    def log_message(self, fmt, *args):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {fmt % args}")

    # -- utilidades --

    def _json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _leer_json(self):
        try:
            length = int(self.headers.get("Content-Length", 0) or 0)
        except ValueError:
            return {}
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}

    def _servir_archivo(self, ruta: Path, base: Path):
        try:
            resuelta = ruta.resolve()
            if not str(resuelta).startswith(str(base.resolve())):
                self.send_error(403, "Forbidden")
                return
        except OSError:
            self.send_error(404, "Not found")
            return
        if not resuelta.is_file():
            self.send_error(404, "Not found")
            return
        ctype = CONTENT_TYPES.get(resuelta.suffix.lower(), "application/octet-stream")
        body = resuelta.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    # -- GET --

    def do_GET(self):
        path = unquote(urlparse(self.path).path)

        if path == "/api/health":
            self._json({
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": datetime.now().isoformat(),
            })
            return

        if path == "/api/catalogo":
            self._json(cargar_catalogo())
            return

        if path == "/api/progreso":
            self._json(leer_progreso())
            return

        if path == "/api/rutas":
            self._json(rutas_activas())
            return

        if path.startswith("/api/modulo/") and path.endswith("/guia"):
            slug = path[len("/api/modulo/"):-len("/guia")].strip("/")
            md = leer_guia(slug)
            if md is None:
                self._json({"slug": slug, "markdown": None}, 404)
            else:
                self._json({"slug": slug, "markdown": md})
            return

        # Imágenes referenciadas por las guías (modulos/<slug>/img/*)
        if path.startswith("/api/modulo/") and "/img/" in path:
            resto = path[len("/api/modulo/"):]
            slug, _, archivo = resto.partition("/img/")
            if (
                not slug or "/" in slug or "\\" in slug or ".." in slug
                or not archivo or "/" in archivo or "\\" in archivo or ".." in archivo
            ):
                self.send_error(404, "Not found")
                return
            img_dir = RAIZ / "modulos" / slug / "img"
            self._servir_archivo(img_dir / archivo, img_dir)
            return

        if path.startswith("/api/quiz/"):
            slug = path[len("/api/quiz/"):].strip("/")
            self._json(datos_quiz(slug))
            return

        # Assets del repo (chibis, iconos CIA, sonidos)
        if path.startswith("/assets/"):
            self._servir_archivo(ASSETS_DIR / path[len("/assets/"):], ASSETS_DIR)
            return

        # Frontend estático
        rel = path.lstrip("/") or "index.html"
        self._servir_archivo(FRONTEND_DIR / rel, FRONTEND_DIR)

    # -- POST --

    def do_POST(self):
        path = unquote(urlparse(self.path).path)

        if path == "/api/progreso":
            data = self._leer_json()
            if not isinstance(data, dict):
                self._json({"detail": "progreso inválido"}, 400)
                return
            actual = leer_progreso()
            actual.update(data)
            guardar_progreso(actual)
            self._json(actual)
            return

        if path == "/api/progreso/reset":
            reset_progreso()
            self._json(leer_progreso())
            return

        if path == "/api/arena/reset":
            self._json({"lineas": reset_arena()})
            return

        self._json({"detail": "no encontrado"}, 404)


def main():
    parser = argparse.ArgumentParser(description="EASML backend (SPA + datos)")
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--host", default="localhost")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print("EASML Framework")
    print(f"  Frontend: http://{args.host}:{args.port}")
    print(f"  Catálogo: http://{args.host}:{args.port}/api/catalogo")
    print("  Ctrl+C para detener\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
