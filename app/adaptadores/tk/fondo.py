"""Fondo de la portada: `EasmlBgCanvas` pre-renderizado con Pillow.

Viñeta radial oscura + grilla técnica con cruces + HUD lateral apagado
(brackets, telemetría, nodos de red), todo en una sola pasada Pillow
cacheada por tamaño. El resize se deboncea 140 ms en `<Configure>` para
no re-renderizar en cada frame del arrastre. Sin Tk fuera de este módulo
la función `render_fondo` es Pillow puro y testeable sin display.
"""

import random
import tkinter as tk

from PIL import Image, ImageDraw, ImageFilter, ImageTk

from app.adaptadores.tk import theme as T

_DEBOUNCE_MS = 140
# Miniatura para la viñeta y la máscara: son suaves, no necesitan full-res.
_MINI = (160, 100)


def _hex_rgb(hex_color: str) -> tuple[int, int, int]:
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def _viñeta(ancho: int, alto: int) -> Image.Image:
    centro, borde = _hex_rgb(T.FONDO_CENTRO), _hex_rgb(T.FONDO_BORDE)
    mini = Image.new("RGB", _MINI)
    px = mini.load()
    mw, mh = _MINI
    for y in range(mh):
        ny = (y / (mh - 1) - 0.5) * 2
        for x in range(mw):
            nx = (x / (mw - 1) - 0.5) * 2
            d = min(1.0, (nx * nx + ny * ny) ** 0.5 * 1.05)
            px[x, y] = tuple(round(c + (b - c) * d) for c, b in zip(centro, borde))
    return mini.resize((ancho, alto), Image.BICUBIC).convert("RGBA")


def _mascara_central(ancho: int, alto: int) -> Image.Image:
    """Alfa radial: centro opaco (oscurece el HUD tras el panel), bordes no."""
    mw, mh = _MINI
    mini = Image.new("L", _MINI)
    px = mini.load()
    for y in range(mh):
        ny = (y / (mh - 1) - 0.5) * 2
        for x in range(mw):
            nx = (x / (mw - 1) - 0.5) * 2
            d = min(1.0, (nx * nx + ny * ny) ** 0.5)
            px[x, y] = round(218 + (26 - 218) * d)
    suave = mini.filter(ImageFilter.GaussianBlur(6))
    return suave.resize((ancho, alto), Image.BICUBIC)


def _hud(ancho: int, alto: int) -> Image.Image:
    """Grilla, marcos, telemetría y nodos: una pasada, alpha baja, sin jitter."""
    capa = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    cian, morado = _hex_rgb(T.CYAN), _hex_rgb(T.MORADO)
    tenue = _hex_rgb(T.TEXTO_DIM)

    # Grilla técnica + cruces en las intersecciones.
    paso = 48
    for x in range(paso, ancho, paso):
        d.line([(x, 0), (x, alto)], fill=cian + (14,), width=1)
        for y in range(paso, alto, paso):
            d.line([(x - 5, y), (x + 5, y)], fill=cian + (26,), width=1)
            d.line([(x, y - 5), (x, y + 5)], fill=cian + (26,), width=1)
    for y in range(paso, alto, paso):
        d.line([(0, y), (ancho, y)], fill=cian + (14,), width=1)

    # Marco exterior morado + borde interior cian tenue.
    d.rectangle([10, 10, ancho - 10, alto - 10], outline=morado + (190,), width=2)
    d.rectangle([16, 16, ancho - 16, alto - 16], outline=cian + (70,), width=1)

    # Brackets de esquina interiores.
    m, brazo = 28, 26
    esquinas = [
        (m, m, 1, 1), (ancho - m, m, -1, 1),
        (m, alto - m, 1, -1), (ancho - m, alto - m, -1, -1),
    ]
    for x, y, sx, sy in esquinas:
        d.line([(x, y), (x + brazo * sx, y)], fill=morado + (170,), width=2)
        d.line([(x, y), (x, y + brazo * sy)], fill=morado + (170,), width=2)

    # Telemetría apagada (abajo a la izquierda) y bloque hex (arriba).
    try:
        from PIL import ImageFont
        f_telemetria = ImageFont.load_default(size=12)
        f_hex = ImageFont.load_default(size=10)
    except Exception:
        f_telemetria = f_hex = None
    d.text((28, alto - 96), "SANDBOX // ISOLATED", font=f_telemetria,
           fill=tenue + (190,))
    d.text((28, alto - 76), "0x7FFF", font=f_telemetria, fill=cian + (140,))
    d.text((28, alto - 56), "ENV_DIR: /directorio_pruebas/", font=f_telemetria,
           fill=tenue + (160,))

    rng = random.Random(1337)  # semilla fija: el HUD no baila entre resizes
    for i in range(7 if ancho >= 1100 else 4):
        hex_bytes = " ".join(f"{rng.randrange(256):02X}" for _ in range(8))
        d.text((28, 34 + i * 16), f"0x{rng.randrange(0x10000):04X}  {hex_bytes}",
               font=f_hex, fill=cian + (95,))

    # Red de nodos a la derecha, posiciones proporcionales al tamaño.
    # Safe area: en ventanas angostas no se dibuja para no invadir el panel.
    if ancho < 1100:
        return capa
    nodos = [(0.80, 0.20), (0.89, 0.28), (0.83, 0.40), (0.93, 0.47),
             (0.81, 0.57), (0.91, 0.66), (0.85, 0.79)]
    pts = [(round(fx * ancho), round(fy * alto)) for fx, fy in nodos]
    enlaces = [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (3, 4), (3, 5), (4, 6), (5, 6), (1, 2)]
    for a, b in enlaces:
        color = (cian if (a + b) % 2 else morado) + (110,)
        d.line([pts[a], pts[b]], fill=color, width=1)
    for i, (x, y) in enumerate(pts):
        color = morado if i % 2 else cian
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=color + (150,),
                  outline=color + (200,), width=1)
    return capa


def render_fondo(ancho: int, alto: int) -> Image.Image:
    """Fondo completo de la portada para un tamaño dado (Pillow puro)."""
    ancho, alto = max(2, ancho), max(2, alto)
    base = _viñeta(ancho, alto)
    base.alpha_composite(_hud(ancho, alto))
    # Fade central: oscurece el centro tras el panel para garantizar contraste.
    tinte = Image.new("RGBA", (ancho, alto), _hex_rgb(T.PANEL_ELEVADO) + (255,))
    tinte.putalpha(_mascara_central(ancho, alto))
    base.alpha_composite(tinte)
    return base.convert("RGB")


class EasmlBgCanvas(tk.Canvas):
    """Canvas de portada: imagen Pillow cacheada, re-render debounceado."""

    def __init__(self, master=None, **kwargs):
        super().__init__(master, bg=T.FONDO_BORDE, highlightthickness=0, **kwargs)
        self._foto: ImageTk.PhotoImage | None = None
        self._tam: tuple[int, int] = (0, 0)
        self._job: str | None = None
        self._item_fondo: int | None = None
        self._items_pie: list[tuple[int, str]] = []
        self.bind("<Configure>", self._al_redimensionar, add="+")
        self.bind("<Destroy>", self._al_destruir, add="+")

    def _al_redimensionar(self, evento):
        if evento.widget is not self:
            return
        tam = (evento.width, evento.height)
        if tam == (1, 1):
            return
        # El pie se recoloca al instante (sin esperar al re-render): si no,
        # durante el resize queda fuera del borde y se ve cortado.
        self._posicionar_pie(*tam)
        if tam == self._tam:
            return
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(_DEBOUNCE_MS, self._redibujar, tam)

    def _al_destruir(self, evento):
        if evento.widget is self and self._job:
            self.after_cancel(self._job)
            self._job = None

    def _redibujar(self, tam: tuple[int, int]) -> None:
        self._job = None
        if min(tam) < 2:
            return
        self._posicionar_pie(*tam)
        if tam == self._tam:
            return
        ancho, alto = tam
        self._foto = ImageTk.PhotoImage(render_fondo(ancho, alto))
        if self._item_fondo is None:
            self._item_fondo = self.create_image(0, 0, anchor="nw",
                                                  image=self._foto, tags="fondo")
        else:
            self.itemconfig(self._item_fondo, image=self._foto)
        self.tag_lower(self._item_fondo)
        self._tam = tam
        self._posicionar_pie(ancho, alto)

    def _posicionar_pie(self, ancho: int, alto: int) -> None:
        """Reubica el pie (versión, abajo a la izquierda) sin esperar al re-render."""
        if min(ancho, alto) < 2:
            return
        for item, lado in self._items_pie:
            x = 24 if lado == "izq" else ancho - 24
            self.coords(item, x, alto - 22)

    def fijar_pie(self, texto: str) -> None:
        """Pie inferior (versión) como texto del Canvas, sin rectángulo.

        Se re-posiciona en cada `<Configure>` con el tamaño ya medido.
        """
        try:
            self.update_idletasks()
        except tk.TclError:
            pass
        self.delete("pie")
        self._items_pie = []
        ancho = max(2, self.winfo_width())
        alto = max(2, self.winfo_height())
        izq = self.create_text(24, alto - 22, text=texto, anchor="w",
                               fill=T.TEXTO_DIM, font=T.fuente(11), tags="pie")
        self._items_pie.append((izq, "izq"))
        self._posicionar_pie(ancho, alto)
