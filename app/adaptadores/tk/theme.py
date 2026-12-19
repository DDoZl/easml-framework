"""Paleta y constantes visuales de la GUI Tk.

Tema único `red_neon` (oscuro): mismos hex y nombres de constante
estables (las vistas y los tests dependen de ellos).
"""

BG = "#0D0F14"
BG_CARD = "#232839"
BG_PANEL = "#1A1D27"
BG_HOVER = "#2B3245"
BG_CONSOLA = "#0A0C10"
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


def fuente(size: int = 12, bold: bool = False) -> tuple:
    """Tupla de fuente Tk; si JetBrains Mono no existe, Tk sustituye la familia."""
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
