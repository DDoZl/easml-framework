#!/usr/bin/env python3
"""Sidecar de escritorio de EASML: backend + APIs de módulos en un proceso.

Electron lo lanza como proceso hijo, espera la línea `EASML_READY <url>`
por stdout y abre la ventana en esa URL. El backend usa un puerto libre
(`--port 0`) y las APIs simuladas conservan sus puertos 8001…8014.

Todo escribe en `--home` (vía `EASML_HOME`): `lab_data/easml.db`,
`lab_data/logs/` y `directorio_pruebas/`. Sin dependencias externas.
"""

import argparse
import os
import signal
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Sidecar de escritorio EASML (backend + APIs simuladas)",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Interfaz del backend (por defecto 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=0,
        help="Puerto del backend; 0 elige uno libre (por defecto)",
    )
    parser.add_argument(
        "--home",
        default=None,
        help="Directorio escribible para lab_data y directorio_pruebas",
    )
    parser.add_argument(
        "--sin-apis",
        action="store_true",
        help="No levantar las APIs de módulos (tests del backend)",
    )
    parser.add_argument(
        "--vigilar-padre",
        action="store_true",
        help="Terminar cuando stdin se cierre (la app Electron murió o salió)",
    )
    return parser.parse_args(argv)


def configurar_home(home):
    """Crea el home escribible y lo expone como EASML_HOME."""
    if not home:
        return None
    ruta = Path(home).expanduser().resolve()
    ruta.mkdir(parents=True, exist_ok=True)
    os.environ["EASML_HOME"] = str(ruta)
    return ruta


def preparar_arena():
    """Asegura lab_data y, si la arena está vacía, despliega las muestras."""
    from core.lab_setup import deploy_sandbox
    from modulos.common.paths import ensure_lab_data_dirs

    rutas = ensure_lab_data_dirs()
    try:
        arena_vacia = not os.path.isdir(rutas.lab_dir) or not os.listdir(rutas.lab_dir)
    except OSError:
        arena_vacia = True
    if arena_vacia:
        deploy_sandbox(rutas)
    return rutas


def iniciar_servidores(host="127.0.0.1", puerto_backend=0, incluir_modulos=True):
    """Arranca backend y APIs en hilos; devuelve (url, servidores)."""
    from backend import server as backend_server

    backend = ThreadingHTTPServer((host, puerto_backend), backend_server.Handler)
    puerto_real = backend.server_address[1]
    threading.Thread(
        target=backend.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
    ).start()
    servidores = [backend]

    if incluir_modulos:
        from api_servers.modulo_api_base import crear_servidor
        from api_servers.modulos_api import leer_modulos, nombre_visible

        for i, mod in enumerate(leer_modulos()):
            slug = mod.get("slug", f"modulo-{i}")
            puerto_mod = backend_server.PUERTO_API_MODULO + i + 1
            try:
                servidor = crear_servidor(slug, nombre_visible(mod), puerto_mod)
            except OSError as exc:
                print(
                    f"[sidecar] API {slug} no pudo abrir el puerto {puerto_mod}: {exc}",
                    file=sys.stderr,
                    flush=True,
                )
                continue
            threading.Thread(
                target=servidor.serve_forever,
                kwargs={"poll_interval": 0.05},
                daemon=True,
            ).start()
            servidores.append(servidor)

    return f"http://{host}:{puerto_real}", servidores


def vigilar_entrada(parar):
    """Termina el sidecar si Electron cierra su stdin (fin del proceso padre)."""
    try:
        while sys.stdin.read(1):
            pass
    except (OSError, ValueError):
        pass
    parar.set()


def detener_servidores(servidores):
    for servidor in reversed(servidores):
        try:
            servidor.shutdown()
            servidor.server_close()
        except OSError:
            pass


def main(argv=None):
    args = parse_args(argv)
    configurar_home(args.home)
    preparar_arena()
    url, servidores = iniciar_servidores(
        args.host, args.port, incluir_modulos=not args.sin_apis
    )
    parar = threading.Event()

    def _senal(_signum, _frame):
        parar.set()

    for nombre in ("SIGTERM", "SIGINT"):
        senal = getattr(signal, nombre, None)
        if senal is not None:
            try:
                signal.signal(senal, _senal)
            except (OSError, ValueError):
                pass

    if args.vigilar_padre:
        threading.Thread(target=vigilar_entrada, args=(parar,), daemon=True).start()
    print(f"EASML_READY {url}", flush=True)
    try:
        while not parar.wait(0.5):
            pass
    except KeyboardInterrupt:
        pass
    finally:
        detener_servidores(servidores)
    return 0


if __name__ == "__main__":
    sys.exit(main())
