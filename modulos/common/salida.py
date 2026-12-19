"""Salida por consola y registro en memoria (extraído de utils.py).

`LOG_LINES` sigue siendo la lista compartida histórica; en modo congelado
(el proceso reutiliza este módulo) `runtime.preparar()` la reinicia entre
ejecuciones para que el historial no se filtre de un script a otro.
"""

import datetime
import re

COLORS = {
    'reset': '\033[0m',
    'red': '\033[91m',
    'green': '\033[92m',
    'yellow': '\033[93m',
    'blue': '\033[94m',
    'magenta': '\033[95m',
    'cyan': '\033[96m',
    'bold': '\033[1m',
}

# Líneas globales para acumular el historial de ejecución
LOG_LINES: list[str] = []


def reiniciar_registro() -> None:
    LOG_LINES.clear()


def log(msg):
    """Agrega un mensaje con marca de tiempo al registro en memoria."""
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    LOG_LINES.append(f'[{ts}] {msg}')


def safe_print(msg):
    """Imprime mensajes en consola protegiendo la codificación de caracteres."""
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode('ascii', errors='replace').decode('ascii'))


def color(text, c):
    """Aplica color ANSI a una cadena de texto."""
    return f"{COLORS.get(c, '')}{text}{COLORS['reset']}"


def banner(modulo_name, descripcion):
    """Dibuja un banner formateado para separar fases y módulos en la interfaz."""
    safe_print(color(f"\n{'=' * 60}", 'cyan'))
    safe_print(color(f"  {modulo_name}", 'bold'))
    safe_print(color(f"  {descripcion}", 'cyan'))
    safe_print(color(f"{'=' * 60}\n", 'cyan'))


_ANSI_RE = re.compile(r'\x1b\[[0-9;]*m')


def strip_ansi(text: str) -> str:
    return _ANSI_RE.sub('', text)
