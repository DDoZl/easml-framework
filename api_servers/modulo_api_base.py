"""
Base común para los servidores API locales de cada módulo.

Cada módulo del laboratorio expone una API REST simulada en su propio
puerto de localhost (8001, 8002, ...), imitando cómo una herramienta
real abriría un canal de red propio. Todo es simulado: no hay red
externa ni payloads reales.

Sin dependencias externas (stdlib only).

Contrato (por módulo):
    GET  /openapi.json          -> especificación OpenAPI 3.0
    GET  /docs                  -> Swagger UI del módulo (su propio puerto)
    GET  /api/v1/status         -> estado (fase + salud de la arena)
    POST /api/v1/setup          -> despliega/restaura la arena (sana)
    POST /api/v1/simulate       -> la amenaza actúa sobre la arena
    POST /api/v1/defense        -> la defensa restaura archivos
    POST /api/v1/cleanup        -> limpia artefactos del módulo

La "arena" es el estado simulado de los 12 archivos de directorio_pruebas
(medido igual que app/adaptadores/disco.py: sanos/total + artefactos).
"""

import hashlib
import html
import json
import random
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

try:
    from core.lab_setup import GENERATOR_MAP
    TOTAL_ARENA = len(GENERATOR_MAP) or 12
except Exception:  # pragma: no cover - defensivo
    TOTAL_ARENA = 12

SWAGGER_DIR = RAIZ / "frontend" / "vendor" / "swagger-ui"

SLUG_ORIGEN_PAYLOAD = "trojan"

# El módulo Troyano (http://localhost:8005) simula además el servidor origen
# desde el que un dropper descarga su payload. Todo es texto plano inofensivo
# con marcadores didácticos: no hay binarios ni código ejecutable.
PAYLOADS_ORIGEN_TROJAN = {
    "factura_2026.pdf.exe": {
        "tipo": "dropper simulado",
        "descripcion": "Factura urgente con doble extensión (.pdf.exe).",
        "tecnica": "Ingeniería social: urgencia financiera + extensión dual.",
        "contenido": (
            "# factura_2026.pdf.exe - PAYLOAD SIMULADO (INOFENSIVO)\n"
            "# Servidor origen: http://localhost:8005\n"
            "# Texto plano educativo: NO es un ejecutable real.\n\n"
            "TROJAN_PAYLOAD_SIMULATION\n"
            "HIDDEN_PAYLOAD_SIMULATION\n"
            "C2_SERVER_ENDPOINT=http://localhost:8005\n\n"
            "# Cadena de entrega simulada:\n"
            "# 1. El usuario descarga la \"factura\" desde el servidor origen.\n"
            "# 2. El dropper pide el módulo principal a /api/v1/payload/payload.bin.\n"
            "# 3. Se abriría una conexión C2 simulada contra este mismo puerto.\n"
            "[SIMULACION] Payload no ejecutado.\n"
        ),
    },
    "update.exe": {
        "tipo": "actualización falsa",
        "descripcion": "Actualización crítica de sistema falsa (update.exe).",
        "tecnica": "Confianza: suplanta una actualización legítima de Windows.",
        "contenido": (
            "# update.exe - PAYLOAD SIMULADO (INOFENSIVO)\n"
            "# Servidor origen: http://localhost:8005\n"
            "# Texto plano educativo: NO es un ejecutable real.\n\n"
            "TROJAN_PAYLOAD_SIMULATION\n"
            "C2_SERVER_ENDPOINT=http://localhost:8005\n\n"
            "# El nombre de actualización genera confianza para que el usuario\n"
            "# ejecute el archivo sin revisar su origen ni su firma.\n"
            "def instalador_legitimo():\n"
            "    # Parte visible (simulada): barra de progreso falsa.\n"
            "    return 'Instalando actualizacion... 100%'\n\n"
            "def payload_oculto():\n"
            "    # PAYLOAD BLOQUEADO - SIMULACION\n"
            "    print('[SIMULACION] Payload no ejecutado')\n"
        ),
    },
    "imagen.jpg.exe": {
        "tipo": "extensión dual",
        "descripcion": "Visor de imágenes falso (.jpg.exe).",
        "tecnica": "Extensión dual: Windows oculta la extensión real .exe.",
        "contenido": (
            "# imagen.jpg.exe - PAYLOAD SIMULADO (INOFENSIVO)\n"
            "# Servidor origen: http://localhost:8005\n"
            "# Texto plano educativo: NO es un ejecutable real.\n\n"
            "TROJAN_PAYLOAD_SIMULATION\n"
            "HIDDEN_PAYLOAD_SIMULATION\n"
            "C2_SERVER_ENDPOINT=http://localhost:8005\n\n"
            "# Truco simulado: si Windows oculta extensiones conocidas,\n"
            "# \"imagen.jpg.exe\" se ve como \"imagen.jpg\" con icono de imagen.\n"
            "[SIMULACION] Visor falso; payload bloqueado.\n"
        ),
    },
    "payload.bin": {
        "tipo": "payload principal",
        "descripcion": "Módulo principal simulado que pide el dropper.",
        "tecnica": "Segunda etapa: descarga y ejecución desde el servidor origen.",
        "contenido": (
            "# payload.bin - PAYLOAD PRINCIPAL SIMULADO (INOFENSIVO)\n"
            "# Servidor origen: http://localhost:8005\n"
            "# Texto plano educativo: NO es un binario real.\n\n"
            "TROJAN_PAYLOAD_SIMULATION\n"
            "C2_SERVER_ENDPOINT=http://localhost:8005/api/v1/status\n\n"
            "# Este archivo representa la segunda etapa que un dropper real\n"
            "# descargaría desde el servidor origen tras la infección inicial.\n"
            "# Aquí solo documentamos la cadena de ataque de forma segura.\n"
            "[SIMULACION] Etapa final bloqueada.\n"
        ),
    },
}

MARCADORES_PAYLOAD = (
    "TROJAN_PAYLOAD_SIMULATION",
    "HIDDEN_PAYLOAD_SIMULATION",
    "C2_SERVER_ENDPOINT",
)

_ORIGEN_CSS = """
  :root { color-scheme: dark; }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: #0D0F14; color: #E6EDF3;
    font-family: "JetBrains Mono", "Cascadia Mono", Consolas, "Courier New", monospace;
    font-size: 14px; line-height: 1.55;
  }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 32px 20px 40px; }
  .hero { border: 1px solid #1B6B7A; border-left: 4px solid #00E5FF; background: #131826; padding: 20px 22px; }
  .kicker { color: #FF2A6D; font-size: 11px; font-weight: 700; letter-spacing: .16em; }
  h1 { margin: 8px 0 6px; font-size: 26px; color: #00E5FF; letter-spacing: .02em; }
  h1 span { color: #8B949E; font-size: 16px; }
  .lead { margin: 0 0 14px; color: #C7D1DE; }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; }
  .chip { border: 1px solid #3A4156; background: #0D0F14; color: #8B949E; font-size: 11px; font-weight: 700; padding: 3px 8px; }
  .chip.cyan { color: #00E5FF; border-color: #1B6B7A; }
  .chip.green { color: #9ECE6A; border-color: #4F6B3A; }
  .aviso { margin: 16px 0; padding: 10px 14px; background: #1A1D27; border: 1px dashed #3A4156; color: #FFB454; font-size: 12px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }
  .card { display: flex; flex-direction: column; gap: 6px; background: #1A1D27; border: 1px solid #3A4156; border-top: 2px solid #BB9AF7; padding: 14px 16px; }
  .card-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
  .file { color: #E6EDF3; font-weight: 700; font-size: 13px; word-break: break-all; }
  .tag { flex: 0 0 auto; color: #BB9AF7; border: 1px solid #6B4FA5; font-size: 10px; font-weight: 700; padding: 1px 6px; white-space: nowrap; }
  .desc { margin: 0; color: #E6EDF3; font-size: 12px; }
  .tech { margin: 0; color: #8B949E; font-size: 11px; }
  .meta { margin: 2px 0 0; color: #8B949E; font-size: 10px; word-break: break-all; }
  .markers { margin: 0 0 8px; color: #FFB454; font-size: 10px; word-break: break-word; }
  .btn {
    margin-top: auto; display: block; text-align: center; text-decoration: none;
    background: #FF2A6D; color: #0D0F14; font-weight: 700; font-size: 12px;
    padding: 8px 10px; border: 1px solid #FF2A6D;
  }
  .btn:hover { background: #00E5FF; border-color: #00E5FF; }
  .foot { margin-top: 18px; display: flex; flex-wrap: wrap; align-items: center; gap: 14px; color: #8B949E; font-size: 11px; }
  .foot a { color: #00E5FF; text-decoration: none; border-bottom: 1px dotted #1B6B7A; }
  .foot a:hover { color: #E6EDF3; }
"""

_ORIGEN_JS = """
(() => {
  const valor = document.getElementById("descargas-valor");
  if (!valor) return;
  const actualizar = (texto) => {
    const n = Number.parseInt(texto, 10);
    if (Number.isFinite(n)) valor.textContent = String(n);
  };
  document.addEventListener("click", async (evento) => {
    const enlace = evento.target instanceof Element
      ? evento.target.closest("a.btn")
      : null;
    if (!enlace) return;
    if (evento.metaKey || evento.ctrlKey || evento.shiftKey || evento.altKey) return;
    evento.preventDefault();
    try {
      const respuesta = await fetch(enlace.href, { cache: "no-store" });
      if (!respuesta.ok) throw new Error(`HTTP ${respuesta.status}`);
      actualizar(respuesta.headers.get("X-EASML-Descargas"));
      const blob = await respuesta.blob();
      const url = URL.createObjectURL(blob);
      const descarga = document.createElement("a");
      descarga.href = url;
      descarga.download = decodeURIComponent(
        new URL(enlace.href).pathname.split("/").pop() || "payload",
      );
      document.body.appendChild(descarga);
      descarga.click();
      descarga.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (_error) {
      window.location.href = enlace.href;
    }
  });
})();
"""


def _payloads_manifiesto(puerto):
    """Lista los payloads simulados con tamaño, hash y marcadores."""
    salida = []
    for nombre, info in PAYLOADS_ORIGEN_TROJAN.items():
        datos = info["contenido"].encode("utf-8")
        salida.append({
            "archivo": nombre,
            "url": f"http://localhost:{puerto}/api/v1/payload/{quote(nombre)}",
            "tipo": info["tipo"],
            "descripcion": info["descripcion"],
            "tecnica": info["tecnica"],
            "tamano_bytes": len(datos),
            "sha256": hashlib.sha256(datos).hexdigest(),
            "marcadores": [m for m in MARCADORES_PAYLOAD if m in info["contenido"]],
        })
    return salida


def _ahora():
    return datetime.now(timezone.utc).isoformat()


class EstadoModulo:
    """Estado en memoria del módulo (arena simulada + fase)."""

    def __init__(self, slug, nombre, version="1.0.0"):
        self.slug = slug
        self.nombre = nombre
        self.version = version
        self.fase = "idle"
        self.total = TOTAL_ARENA
        self.sanos = TOTAL_ARENA
        self.artefactos = 0
        self.lock = threading.Lock()
        self.rng = random.Random(slug)
        self.origen_payload = slug == SLUG_ORIGEN_PAYLOAD
        self.descargas_payload = 0

    def snapshot(self):
        with self.lock:
            return {
                "module_id": self.slug,
                "nombre": self.nombre,
                "version": self.version,
                "fase": self.fase,
                "sanos": self.sanos,
                "total": self.total,
                "artefactos": self.artefactos,
                "timestamp": _ahora(),
            }

    def setup(self):
        with self.lock:
            self.sanos = self.total
            self.artefactos = 0
            self.fase = "idle"
            return self._estado()

    def simulate(self):
        with self.lock:
            dano = self.rng.randint(1, 3)
            self.sanos = max(0, self.sanos - dano)
            nuevos = self.rng.randint(0, 2)
            self.artefactos += nuevos
            self.fase = "simulando"
            estado = self._estado()
            estado["dano"] = dano
            return estado

    def defense(self):
        with self.lock:
            restaurado = min(self.total - self.sanos, self.rng.randint(2, 4))
            self.sanos += restaurado
            if self.artefactos > 0:
                self.artefactos -= self.rng.randint(0, 1)
            self.fase = "defendiendo"
            estado = self._estado()
            estado["restaurado"] = restaurado
            return estado

    def cleanup(self):
        with self.lock:
            self.sanos = self.total
            self.artefactos = 0
            self.fase = "idle"
            return self._estado()

    def registrar_descarga_payload(self):
        with self.lock:
            self.descargas_payload += 1
            return self.descargas_payload

    def manifiesto_payload(self, puerto):
        with self.lock:
            descargas = self.descargas_payload
            fase = self.fase
        return {
            "servidor": "origen-payload-simulado",
            "module_id": self.slug,
            "puerto": puerto,
            "origen": f"http://localhost:{puerto}",
            "fase": fase,
            "descargas": descargas,
            "simulado": True,
            "aviso": (
                "Servidor origen de payload 100% simulado: archivos de texto "
                "plano inofensivos para el laboratorio educativo."
            ),
            "payloads": _payloads_manifiesto(puerto),
        }

    def _estado(self):
        return {
            "module_id": self.slug,
            "sanos": self.sanos,
            "total": self.total,
            "artefactos": self.artefactos,
            "fase": self.fase,
            "timestamp": _ahora(),
        }


def construir_openapi(estado, puerto):
    """Genera la especificación OpenAPI 3.0 del módulo."""
    estado_arena = {
        "type": "object",
        "properties": {
            "module_id": {"type": "string"},
            "sanos": {"type": "integer", "description": "Archivos sanos de la arena"},
            "total": {"type": "integer", "description": "Archivos base de la arena"},
            "artefactos": {"type": "integer", "description": "Artefactos del bicho en la arena"},
            "fase": {"type": "string"},
            "timestamp": {"type": "string"},
        },
    }
    spec = {
        "openapi": "3.0.3",
        "info": {
            "title": f"{estado.nombre} API (simulada)",
            "version": estado.version,
            "description": (
                "API local simulada del módulo. Solo para el laboratorio "
                "educativo: no ejecuta payloads reales ni usa red externa."
            ),
        },
        "servers": [{"url": f"http://localhost:{puerto}"}],
        "paths": {
            "/api/v1/status": {
                "get": {
                    "tags": ["estado"],
                    "summary": "Estado actual del módulo y de la arena",
                    "operationId": "getStatus",
                    "responses": {
                        "200": {
                            "description": "Estado del módulo",
                            "content": {"application/json": {"schema": estado_arena}},
                        }
                    },
                }
            },
            "/api/v1/setup": {
                "post": {
                    "tags": ["arena"],
                    "summary": "Despliega o restaura la arena (archivos sanos)",
                    "operationId": "setup",
                    "responses": {"200": {"description": "Arena restaurada"}},
                }
            },
            "/api/v1/simulate": {
                "post": {
                    "tags": ["simulación"],
                    "summary": "La amenaza actúa sobre la arena",
                    "operationId": "simulate",
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "action": {
                                            "type": "string",
                                            "default": "scan",
                                            "description": "Acción simulada (scan, inject, exfiltrate…)",
                                        },
                                        "target": {
                                            "type": "string",
                                            "default": "internal",
                                            "description": "Objetivo simulado",
                                        },
                                    },
                                }
                            }
                        }
                    },
                    "responses": {"200": {"description": "Resultado de la simulación"}},
                }
            },
            "/api/v1/defense": {
                "post": {
                    "tags": ["defensa"],
                    "summary": "La defensa restaura archivos de la arena",
                    "operationId": "defense",
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "clean": {
                                            "type": "boolean",
                                            "default": False,
                                            "description": "Eliminar artefactos durante la defensa",
                                        }
                                    },
                                }
                            }
                        }
                    },
                    "responses": {"200": {"description": "Resultado de la defensa"}},
                }
            },
            "/api/v1/cleanup": {
                "post": {
                    "tags": ["limpieza"],
                    "summary": "Limpia los artefactos del módulo",
                    "operationId": "cleanup",
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "force": {
                                            "type": "boolean",
                                            "default": False,
                                            "description": "Forzar la limpieza",
                                        }
                                    },
                                }
                            }
                        }
                    },
                    "responses": {"200": {"description": "Resultado de la limpieza"}},
                }
            },
        },
    }

    if estado.origen_payload:
        spec["info"]["title"] = (
            f"Servidor origen de payload · {estado.nombre} (simulado)"
        )
        spec["info"]["description"] = (
            "Servidor origen de payload simulado del módulo Troyano (ZEUS) "
            "y API local del laboratorio. Sirve droppers y payload de texto "
            "plano 100% inofensivos: no hay binarios reales ni red externa."
        )
        spec["paths"]["/api/v1/payload"] = {
            "get": {
                "tags": ["origen-payload"],
                "summary": "Manifiesto de payloads simulados del servidor origen",
                "operationId": "listOriginPayloads",
                "responses": {
                    "200": {
                        "description": "Lista de payloads simulados y descargas",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "servidor": {"type": "string"},
                                        "module_id": {"type": "string"},
                                        "origen": {"type": "string"},
                                        "descargas": {"type": "integer"},
                                        "simulado": {"type": "boolean"},
                                        "payloads": {
                                            "type": "array",
                                            "items": {
                                                "type": "object",
                                                "properties": {
                                                    "archivo": {"type": "string"},
                                                    "url": {"type": "string"},
                                                    "tipo": {"type": "string"},
                                                    "descripcion": {"type": "string"},
                                                    "tecnica": {"type": "string"},
                                                    "tamano_bytes": {"type": "integer"},
                                                    "sha256": {"type": "string"},
                                                    "marcadores": {
                                                        "type": "array",
                                                        "items": {"type": "string"},
                                                    },
                                                },
                                            },
                                        },
                                    },
                                },
                            }
                        },
                    }
                },
            }
        }
        spec["paths"]["/api/v1/payload/{archivo}"] = {
            "get": {
                "tags": ["origen-payload"],
                "summary": "Descarga un payload simulado (texto plano inofensivo)",
                "operationId": "downloadOriginPayload",
                "parameters": [
                    {
                        "name": "archivo",
                        "in": "path",
                        "required": True,
                        "description": "Nombre del payload simulado",
                        "schema": {
                            "type": "string",
                            "enum": list(PAYLOADS_ORIGEN_TROJAN.keys()),
                        },
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Payload simulado descargable",
                        "content": {
                            "application/octet-stream": {
                                "schema": {"type": "string", "format": "binary"}
                            }
                        },
                    },
                    "404": {"description": "Payload no encontrado"},
                },
            }
        }
    return spec


def construir_origen_html(estado, puerto):
    """Portada HTML del servidor origen de payload simulado (Troyano)."""
    manifiesto = estado.manifiesto_payload(puerto)
    tarjetas = []
    for payload in manifiesto["payloads"]:
        marcadores = " · ".join(payload["marcadores"])
        tarjetas.append(f"""
      <article class="card">
        <div class="card-head">
          <span class="file">{html.escape(payload["archivo"])}</span>
          <span class="tag">{html.escape(payload["tipo"])}</span>
        </div>
        <p class="desc">{html.escape(payload["descripcion"])}</p>
        <p class="tech">{html.escape(payload["tecnica"])}</p>
        <p class="meta">{payload["tamano_bytes"]} bytes · sha256 {html.escape(payload["sha256"][:16])}…</p>
        <p class="markers">{html.escape(marcadores)}</p>
        <a class="btn" href="/api/v1/payload/{quote(payload["archivo"])}">DESCARGAR SIMULACIÓN</a>
      </article>""")
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Origen de payload simulado · {html.escape(estado.nombre)}</title>
  <style>{_ORIGEN_CSS}</style>
</head>
<body>
  <main class="wrap">
    <header class="hero">
      <div class="kicker">SERVIDOR ORIGEN DE PAYLOAD · SIMULADO</div>
      <h1>{html.escape(estado.nombre)} <span>:{puerto}</span></h1>
      <p class="lead">Módulo 05 · Troyano — así se vería el servidor desde el que un dropper descarga su payload.</p>
      <div class="chips">
        <span class="chip cyan">EN LÍNEA · localhost:{puerto}</span>
        <span class="chip green">100% INOFENSIVO</span>
        <span class="chip" id="chip-descargas" aria-live="polite">DESCARGAS SIMULADAS: <span id="descargas-valor">{manifiesto["descargas"]}</span></span>
      </div>
    </header>
    <div class="aviso">Todo el contenido es texto plano educativo con marcadores didácticos. No hay binarios reales, código ejecutable ni red externa.</div>
    <section class="grid">
      {''.join(tarjetas)}
    </section>
    <footer class="foot">
      <span>API del módulo:</span>
      <a href="/docs">Swagger UI</a>
      <a href="/openapi.json">OpenAPI 3.0</a>
      <a href="/api/v1/payload">Manifiesto JSON</a>
      <a href="/api/v1/status">Estado</a>
    </footer>
  </main>
  <script>{_ORIGEN_JS}</script>
</body>
</html>"""


def construir_docs_html(slug, puerto):
    """Página HTML de Swagger UI del módulo (apunta a su /openapi.json)."""
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>API {slug} — Swagger UI</title>
  <link rel="stylesheet" href="/docs/swagger-ui.css">
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="/docs/swagger-ui-bundle.js"></script>
  <script>
    window.onload = () => window.SwaggerUIBundle({{
      url: "http://localhost:{puerto}/openapi.json",
      domNode: document.getElementById("swagger-ui"),
      deepLinking: false
    }});
  </script>
</body>
</html>
"""


def crear_handler(estado, puerto):
    """Crea la clase handler ligada al estado y puerto del módulo."""

    class Handler(BaseHTTPRequestHandler):
        server_version = f"EASML-{estado.slug}/1.0"

        def log_message(self, fmt, *args):
            print(f"[{estado.slug}:{puerto}] {fmt % args}")

        # ---- utilidades ----

        def _cors(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _json(self, payload, status=200):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _leer_body(self):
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

        def _archivo_vendor(self, nombre, content_type):
            ruta = SWAGGER_DIR / nombre
            if not ruta.is_file():
                self._json({
                    "detail": "Swagger UI no vendorizado en frontend/vendor/swagger-ui/",
                }, 404)
                return
            body = ruta.read_bytes()
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _html(self, html_texto):
            body = html_texto.encode("utf-8")
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _descargar_payload(self, nombre):
            info = PAYLOADS_ORIGEN_TROJAN.get(nombre)
            if not info:
                self._json({
                    "detail": "payload simulado no encontrado",
                    "disponibles": list(PAYLOADS_ORIGEN_TROJAN),
                }, 404)
                return
            descargas = estado.registrar_descarga_payload()
            body = info["contenido"].encode("utf-8")
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header(
                "Content-Disposition", f'attachment; filename="{nombre}"'
            )
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-EASML-Simulacion", "inofensivo")
            self.send_header("X-EASML-Descargas", str(descargas))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        # ---- verbos ----

        def do_OPTIONS(self):
            self.send_response(204)
            self._cors()
            self.end_headers()

        def do_GET(self):
            path = urlparse(self.path).path

            if estado.origen_payload and path == "/":
                self._html(construir_origen_html(estado, puerto))
                return
            if estado.origen_payload and path == "/api/v1/payload":
                self._json(estado.manifiesto_payload(puerto))
                return
            if estado.origen_payload and path.startswith("/api/v1/payload/"):
                nombre = unquote(path[len("/api/v1/payload/"):])
                self._descargar_payload(nombre)
                return

            if path == "/openapi.json":
                self._json(construir_openapi(estado, puerto))
            elif path == "/docs":
                self._html(construir_docs_html(estado.slug, puerto))
            elif path == "/docs/swagger-ui.css":
                self._archivo_vendor("swagger-ui.css", "text/css; charset=utf-8")
            elif path == "/docs/swagger-ui-bundle.js":
                self._archivo_vendor("swagger-ui-bundle.js",
                                     "application/javascript; charset=utf-8")
            elif path == "/api/v1/status":
                self._json(estado.snapshot())
            elif path in ("/", "/api/v1"):
                endpoints = ["/api/v1/status", "/api/v1/setup",
                             "/api/v1/simulate", "/api/v1/defense",
                             "/api/v1/cleanup"]
                if estado.origen_payload:
                    endpoints += ["/api/v1/payload",
                                  "/api/v1/payload/{archivo}"]
                self._json({
                    "module_id": estado.slug,
                    "docs": f"http://localhost:{puerto}/docs",
                    "openapi": f"http://localhost:{puerto}/openapi.json",
                    "endpoints": endpoints,
                })
            else:
                self._json({"detail": "no encontrado"}, 404)

        def do_POST(self):
            path = urlparse(self.path).path
            body = self._leer_body()

            if path == "/api/v1/setup":
                res = estado.setup()
                res["ok"] = True
                self._json(res)
            elif path == "/api/v1/simulate":
                res = estado.simulate()
                res.update({
                    "operation": body.get("action", "scan"),
                    "target": body.get("target", "internal"),
                    "status": "simulated",
                    "risk_level": "high" if res.get("dano", 0) >= 3 else "medium",
                })
                if estado.origen_payload:
                    res.update({
                        "origin_server": f"http://localhost:{puerto}",
                        "origin_manifest": f"http://localhost:{puerto}/api/v1/payload",
                        "payload_url": (
                            f"http://localhost:{puerto}/api/v1/payload/"
                            "factura_2026.pdf.exe"
                        ),
                    })
                self._json(res)
            elif path == "/api/v1/defense":
                res = estado.defense()
                res.update({
                    "defense_executed": True,
                    "threat_level": "neutralized",
                    "clean": bool(body.get("clean", False)),
                })
                self._json(res)
            elif path == "/api/v1/cleanup":
                res = estado.cleanup()
                res.update({
                    "cleaned": True,
                    "force": bool(body.get("force", False)),
                })
                self._json(res)
            else:
                self._json({"detail": "no encontrado"}, 404)

    return Handler


def crear_servidor(slug, nombre, puerto, version="1.0.0"):
    """Crea (sin arrancar) el servidor HTTP del módulo."""
    estado = EstadoModulo(slug, nombre, version)
    handler = crear_handler(estado, puerto)
    return ThreadingHTTPServer(("localhost", puerto), handler)


def lanzar_modulo(slug, nombre, puerto, version="1.0.0"):
    """Crea y arranca el servidor HTTP del módulo (bloqueante)."""
    servidor = crear_servidor(slug, nombre, puerto, version)

    print(f"[{slug}] API simulada en http://localhost:{puerto}")
    print(f"[{slug}] Swagger UI en http://localhost:{puerto}/docs")

    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print(f"\n[{slug}] detenido")
    finally:
        servidor.server_close()
