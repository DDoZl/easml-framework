"""`CyberScrollbar`: scrollbar vertical sobre Canvas, sin flechas.

Compatible con `tk.Text`, `tk.Listbox` y `tk.Canvas` vía el par
`set(primero, ultimo)` / comando `yview`: el widget asociado se enlaza
con `yscrollcommand=sb.set` y el scrollbar recibe su `yview` con
`fijar_comando`. Riel oscuro con borde sutil y thumb que cambia de
color en hover/arrastre; se oculta cuando todo el contenido cabe.

La rueda se enlaza por widget (scrollbar y objetivo), nunca con
`bind_all`, y se des-enlaza al destruir el scrollbar.
"""

import tkinter as tk

from app.adaptadores.tk import theme as T

_ANCHO = 14
_THUMB_MIN = 28
_PASO_RUEDA = 0.1


def _clamp(valor: float, minimo: float = 0.0, maximo: float = 1.0) -> float:
    return min(maximo, max(minimo, valor))


class CyberScrollbar(tk.Canvas):
    """Scrollbar vertical Canvas: riel + thumb proporcional arrastrable."""

    def __init__(self, master=None, *, comando=None, **kwargs):
        kwargs.setdefault("width", _ANCHO)
        kwargs.setdefault("takefocus", 0)
        super().__init__(master, bg=T.SCROLL_RIEL, highlightthickness=0,
                         **kwargs)
        self._comando = comando
        self._primero = 0.0
        self._ultimo = 1.0
        self._hover = False
        self._arrastrando = False
        self._drag_offset = 0.0
        self._rueda_ids: list[tuple[tk.Widget, str, str]] = []
        self._riel = self.create_rectangle(0, 0, _ANCHO, 10, fill=T.SCROLL_RIEL,
                                            outline=T.SCROLL_BORDE, width=1,
                                            tags="riel")
        self._thumb = self.create_rectangle(2, 0, _ANCHO - 2, _THUMB_MIN,
                                             fill=T.SCROLL_THUMB, outline="",
                                             tags="thumb")
        self.bind("<Configure>", self._al_configurar, add="+")
        self.bind("<Destroy>", self._al_destruir, add="+")
        self.bind("<Enter>", lambda e: self._fijar_hover(True))
        self.bind("<Leave>", lambda e: self._fijar_hover(False))
        self.bind("<ButtonPress-1>", self._al_press)
        self.bind("<B1-Motion>", self._al_motion)
        self.bind("<ButtonRelease-1>", self._al_release)
        self._enlazar_rueda(self)

    # ── API compatible con tk.Scrollbar ────────────────────────────────
    def fijar_comando(self, comando) -> None:
        """Guarda el `yview` del widget asociado (equivalente a config command)."""
        self._comando = comando

    def set(self, primero, ultimo) -> None:
        """Callback de `yscrollcommand`: recibe la fracción visible."""
        try:
            p, u = _clamp(float(primero)), _clamp(float(ultimo))
        except (TypeError, ValueError):
            return
        self._primero, self._ultimo = p, max(u, p)
        self._redibujar()

    def vincular_objetivo(self, objetivo: tk.Widget) -> None:
        """Enlaza la rueda del ratón sobre el widget asociado (sin bind_all)."""
        self._enlazar_rueda(objetivo)

    # ── Dibujo ─────────────────────────────────────────────────────────
    def _visible(self) -> float:
        return self._ultimo - self._primero

    def _geometria(self) -> tuple[float, float, float]:
        """(top_abs, largo, max_top_rel) del thumb dentro del riel."""
        alto = max(4, self.winfo_height())
        track = max(1, alto - 2)
        visible = self._visible()
        largo = track if visible >= 0.999 else max(min(_THUMB_MIN, track),
                                                   visible * track)
        max_top = max(0.0, track - largo)
        denom = max(1e-9, 1.0 - visible)
        top_rel = _clamp(max_top * self._primero / denom, 0.0, max_top)
        return 1 + top_rel, largo, max_top

    def _color(self) -> str:
        if self._arrastrando:
            return T.SCROLL_ARRASTRE
        return T.SCROLL_HOVER if self._hover else T.SCROLL_THUMB

    def _redibujar(self) -> None:
        ancho, alto = self.winfo_width(), self.winfo_height()
        if min(ancho, alto) < 3:
            return
        self.coords(self._riel, 0, 0, ancho, alto)
        top, largo, _ = self._geometria()
        self.coords(self._thumb, 2, top, ancho - 2, top + largo)
        self.itemconfig(self._thumb, fill=self._color(),
                        state="hidden" if self._visible() >= 0.999 else "normal")

    def _fijar_hover(self, activo: bool) -> None:
        self._hover = activo
        self.itemconfig(self._thumb, fill=self._color())

    # ── Arrastre y clic en riel ────────────────────────────────────────
    def _mover_a_top(self, top_rel: float) -> None:
        _, _, max_top = self._geometria()
        if max_top <= 0 or self._comando is None:
            return
        primero = _clamp(top_rel / max_top * max(1e-9, 1.0 - self._visible()))
        self._comando("moveto", primero)

    def _al_press(self, evento) -> None:
        if self._visible() >= 0.999:
            return
        top, largo, max_top = self._geometria()
        self._arrastrando = True
        if top <= evento.y <= top + largo:
            self._drag_offset = evento.y - top
        else:
            # Clic en el riel: centrar el thumb en la posición del clic.
            self._mover_a_top(_clamp(evento.y - 1 - largo / 2, 0.0, max_top))
            top, largo, _ = self._geometria()
            self._drag_offset = evento.y - top
        self._fijar_hover(self._hover)

    def _al_motion(self, evento) -> None:
        if not self._arrastrando:
            return
        _, _, max_top = self._geometria()
        top_rel = _clamp(evento.y - self._drag_offset - 1, 0.0, max_top)
        self._mover_a_top(top_rel)

    def _al_release(self, _evento=None) -> None:
        self._arrastrando = False
        self.itemconfig(self._thumb, fill=self._color())

    # ── Rueda del ratón, acotada por widget ────────────────────────────
    def _enlazar_rueda(self, widget: tk.Widget) -> None:
        enlaces = [
            ("<Button-4>", lambda e: self._paso_rueda(-1)),   # Linux/X11 arriba
            ("<Button-5>", lambda e: self._paso_rueda(1)),    # Linux/X11 abajo
            ("<MouseWheel>", self._al_mousewheel),            # Windows/macOS
        ]
        for secuencia, handler in enlaces:
            funcid = widget.bind(secuencia, handler, add="+")
            if funcid:
                self._rueda_ids.append((widget, secuencia, funcid))

    def _paso_rueda(self, direccion: int) -> None:
        if self._comando is None:
            return
        nuevo = _clamp(self._primero + direccion * _PASO_RUEDA)
        self._comando("moveto", nuevo)

    def _al_mousewheel(self, evento) -> None:
        try:
            delta = evento.delta
        except Exception:
            return
        if delta:
            self._paso_rueda(-1 if delta > 0 else 1)

    # ── Ciclo de vida ──────────────────────────────────────────────────
    def _al_configurar(self, evento) -> None:
        if evento.widget is self:
            self._redibujar()

    def _al_destruir(self, evento) -> None:
        if evento.widget is not self:
            return
        self._arrastrando = False
        for widget, secuencia, funcid in self._rueda_ids:
            try:
                widget.unbind(secuencia, funcid)
            except tk.TclError:
                pass
        self._rueda_ids = []
