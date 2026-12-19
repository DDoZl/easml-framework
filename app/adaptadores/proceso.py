"""Ejecutor de scripts (`EjecutorScripts`): subprocess en dev, runpy congelado.

Emite eventos serializables (`app.aplicacion.puertos.Evento`, contrato
`contracts/v1/eventos.schema.json`): cualquier UI —Tk hoy, TS mañana—
consume `linea`/`fin`/`error` sin conocer Python. En congelado no hay
intérprete para relanzar (`sys.executable` es el propio binario), así que
el script corre en-proceso vía runpy capturando `sys.exit`.

"""

import os
import subprocess
import sys
import threading

from app.aplicacion.puertos import Evento, OnEvento
from modulos.common.utils import strip_ansi

_DIR_RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TIMEOUT_SEGUNDOS = 120


def lineas_limpias(salida: str) -> list[str]:
    """Normaliza la salida de un script: sin ANSI, sin líneas vacías."""
    limpia = strip_ansi(salida)
    return [linea for linea in (l.strip() for l in limpia.strip().split("\n")) if linea]


def _es_congelado() -> bool:
    return getattr(sys, "frozen", False)


def _correr_interno(script_path: str, args: tuple[str, ...] = ()) -> tuple[str, int]:
    """Ejecuta un script en-proceso (congelado) capturando stdout/stderr."""
    import contextlib
    import io
    import runpy

    # LOG_LINES es global de modulos.common.utils: en-proceso persistiría
    # entre ejecuciones; se reinicia al entrar cada script.
    try:
        from modulos.common import salida as _salida
        _salida.LOG_LINES.clear()
    except Exception:  # noqa: BLE001 - el reinicio es best-effort
        pass

    buf = io.StringIO()
    codigo = 0
    argv_previo = sys.argv
    sys.argv = [script_path, *args]
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            runpy.run_path(script_path, run_name="__main__")
    except SystemExit as e:
        codigo = 0 if e.code in (None, 0) else 1
    except Exception as e:  # noqa: BLE001 - el fallo se reporta como línea
        buf.write(f"[ERROR] interno: {e}\n")
        codigo = 1
    finally:
        sys.argv = argv_previo
    return buf.getvalue(), codigo


class EjecutorProcesos:
    def __init__(self):
        self._lock = threading.Lock()
        self.ejecutando = False

    # ── Núcleo síncrono ────────────────────────────────────────────────
    def ejecutar_crudo(self, script_path: str,
                       args: tuple[str, ...] = ()) -> tuple[str, int]:
        if _es_congelado():
            return _correr_interno(script_path, args)
        try:
            proc = subprocess.run(
                [sys.executable, script_path, *args],
                capture_output=True, text=True, cwd=_DIR_RAIZ,
                timeout=TIMEOUT_SEGUNDOS,
            )
        except subprocess.TimeoutExpired:
            return f"[TIMEOUT] superó {TIMEOUT_SEGUNDOS}s", 1
        return proc.stdout + proc.stderr, proc.returncode

    def ejecutar_sync(self, script_path: str) -> bool:
        try:
            _salida, codigo = self.ejecutar_crudo(script_path)
        except Exception:  # noqa: BLE001 - bool de éxito, sin líneas
            return False
        return codigo == 0

    def ejecutar(self, script_path: str, etiqueta: str, on_evento: OnEvento) -> None:
        try:
            salida, codigo = self.ejecutar_crudo(script_path)
        except Exception as e:  # noqa: BLE001 - cualquier fallo llega como evento
            on_evento(Evento("error", f"[ERROR] {etiqueta}: {e}", 1, etiqueta))
            return
        for linea in lineas_limpias(salida):
            on_evento(Evento("linea", linea))
        on_evento(Evento("fin", "", codigo, etiqueta))

    def ejecutar_async(self, script_path: str, etiqueta: str, on_evento: OnEvento) -> bool:
        if not self._lock.acquire(blocking=False):
            return False
        self.ejecutando = True

        def _hilo():
            try:
                self.ejecutar(script_path, etiqueta, on_evento)
            finally:
                self.ejecutando = False
                self._lock.release()

        threading.Thread(target=_hilo, daemon=True).start()
        return True
