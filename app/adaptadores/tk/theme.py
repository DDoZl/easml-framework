"""Paleta y constantes visuales de la GUI Tk.

Tema único `red_neon` (oscuro): mismos hex y nombres de constante
estables (las vistas y los tests dependen de ellos).
"""

BG = "#0D0F14"
BG_CARD = "#232839"
BG_PANEL = "#1A1D27"
BG_HOVER = "#2B3245"
BG_CONSOLA = "#0A0C10"
FONDO_CENTRO = "#110C1D"
FONDO_BORDE = "#06050B"
PANEL_ELEVADO = "#120D1D"
BORDE_CIAN = "#1B6B7A"
SCROLL_RIEL = "#0D1020"
SCROLL_BORDE = "#1E293B"
SCROLL_THUMB = "#2B3558"
SCROLL_HOVER = "#22D3EE"
SCROLL_ARRASTRE = "#A855F7"
TEXTO = "#E6EDF3"
TEXTO_DIM = "#8B949E"
TEXTO_CONSOLA = "#9ECE6A"
ACCENT = "#00E5FF"
BORDE = "#3A4156"

ROJO = "#FF2A6D"
AZUL = "#00E5FF"
VERDE = "#9ECE6A"
AMARILLO = "#FFB454"
CYAN = "#00E5FF"
MORADO = "#BB9AF7"
NARANJA = "#FF9E64"

TEXTO_SOBRE_NEON = "#0D0F14"

FUENTE = "JetBrains Mono"

ESCALA_MIN = 0.85
ESCALA_MAX = 1.35
_escala_ui = 1.0


def fijar_escala(valor) -> float:
    """Fija el factor global de escala de UI (clamp 0.85–1.35)."""
    global _escala_ui
    try:
        v = float(valor)
    except (TypeError, ValueError):
        v = 1.0
    _escala_ui = min(ESCALA_MAX, max(ESCALA_MIN, round(v, 2)))
    return _escala_ui


def escala_ui() -> float:
    return _escala_ui


def escalar(px: float) -> int:
    """Escala un padding/margen en píxeles según el factor global."""
    return max(1, int(round(px * _escala_ui)))


def fuente(size: int = 12, bold: bool = False) -> tuple:
    """Tupla de fuente Tk (escalada); si JetBrains Mono no existe, Tk sustituye la familia."""
    size = max(1, int(round(size * _escala_ui)))
    return (FUENTE, size, "bold") if bold else (FUENTE, size)


COLOR_CIA = {
    "Confidencialidad": CYAN,
    "Integridad": MORADO,
    "Disponibilidad": NARANJA,
}


def icono_modulo(nombre: str) -> str:
    """Ruta del icono dentro de assets/."""
    return f"modulos/{nombre}.png"


def icono_cia(cia: str) -> str:
    return f"cia_{cia.lower()}.png"
