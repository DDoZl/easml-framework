"""Vistas de contenido Tk: builders que pintan en un Frame padre dado.

Vistas de la aplicación (dashboard, tutorial, módulo, guía, menú de
historia, mapa, jefes, ajustes, combate y portada). Cada builder vacía
el padre y construye widgets stdlib, sin dependencias.
"""

import os
import tkinter as tk
import webbrowser
from collections import Counter
from tkinter import ttk

from app.adaptadores.tk import markdown as md
from app.adaptadores.tk import theme as T
from app.adaptadores.tk.scrollbar import CyberScrollbar
from app.aplicacion.servicios import ServicioLaboratorio
from app.dominio.progreso import ProgresoCampania
from modulos.common.paths import base_recursos


def limpiar(parent: tk.Widget) -> None:
    for w in parent.winfo_children():
        w.destroy()


def titulo(parent, texto: str) -> tk.Label:
    lbl = tk.Label(parent, text=texto, font=T.fuente(20, True),
                   fg=T.TEXTO, bg=T.BG, anchor="w")
    lbl.pack(fill="x", pady=(0, 8))
    return lbl


def tarjeta(parent, expandir: bool = False) -> tk.Frame:
    fr = tk.Frame(parent, bg=T.BG_CARD, highlightbackground=T.BORDE,
                  highlightthickness=1, padx=T.escalar(12), pady=T.escalar(10))
    fr.pack(fill="x", pady=4, expand=expandir)
    return fr


def etiqueta(parent, texto: str, fg: str = T.TEXTO, size: int = 12,
             bold: bool = False, **kw) -> tk.Label:
    wraplength = kw.pop("wraplength", 0)
    if wraplength:
        wraplength = int(wraplength * T.escala_ui())
    lbl = tk.Label(parent, text=texto, font=T.fuente(size, bold), fg=fg,
                   bg=kw.pop("bg", parent.cget("bg")), anchor=kw.pop("anchor", "w"),
                   justify="left", wraplength=wraplength, **kw)
    return lbl


def boton(parent, texto: str, handler, fg: str = T.TEXTO, bg: str = T.BG_PANEL,
          **pack_kw) -> tk.Button:
    b = tk.Button(parent, text=texto, font=T.fuente(12), fg=fg, bg=bg,
                  activebackground=T.BG_HOVER, activeforeground=T.TEXTO,
                  relief="flat", cursor="hand2",
                  command=(lambda: handler()) if handler else None)
    b.pack(side=pack_kw.pop("side", "left"),
           padx=pack_kw.pop("padx", T.escalar(3)),
           pady=pack_kw.pop("pady", T.escalar(3)), **pack_kw)
    return b


def pintar_activa(botones: list[tk.Button], idx: int) -> None:
    """Pinta el botón activo de una lista de menú (foco único, sin doble borde).

    El botón principal (`_principal`) queda cian siempre; el activo suma
    borde claro. Los secundarios activos se elevan sobre el panel.
    """
    for i, b in enumerate(botones):
        if not b.winfo_exists():
            continue
        activo = i == idx
        if getattr(b, "_principal", False):
            b.config(bg=T.ACCENT, fg=T.TEXTO_SOBRE_NEON,
                     highlightthickness=2,
                     highlightbackground=T.TEXTO if activo else T.ACCENT)
        elif activo:
            b.config(bg=T.ROJO if getattr(b, "_danger", False) else T.BG_HOVER,
                     fg=T.TEXTO, highlightthickness=2,
                     highlightbackground=T.ACCENT)
        else:
            b.config(bg=T.PANEL_ELEVADO,
                     fg=T.ROJO if getattr(b, "_danger", False) else T.MORADO,
                     highlightthickness=2, highlightbackground=T.BORDE)


def _panel_modal(root):
    """Overlay modal dentro de la ventana principal (sin Toplevel extra).

    Estilo SPA: un Frame centrado sobre el contenido actual; el grab lo
    pone `main` sobre este widget. Devuelve el propio panel.
    """
    return tk.Frame(root, bg=T.PANEL_ELEVADO, highlightthickness=2,
                    highlightbackground=T.BORDE_CIAN,
                    padx=T.escalar(22), pady=T.escalar(18))


def _boton_modal(parent, texto: str, comando, principal: bool = False,
                 danger: bool = False) -> tk.Button:
    b = tk.Button(parent, text=texto, command=comando, width=16,
                  font=T.fuente(12, True), relief="flat", cursor="hand2",
                  padx=T.escalar(10), pady=T.escalar(6))
    b._principal = principal  # type: ignore[attr-defined]
    b._danger = danger  # type: ignore[attr-defined]
    return b


def vista_modal_salir(root, on_confirmar=None, on_cancelar=None):
    """Confirmación de salida. Devuelve (overlay, [CANCELAR, SALIR])."""
    panel = _panel_modal(root)
    etiqueta(panel, "¿SALIR DE EASML?", fg=T.TEXTO, size=18, bold=True,
             bg=T.PANEL_ELEVADO, anchor="center").pack(pady=(0, 6))
    etiqueta(panel, "El progreso se guarda automáticamente.",
             fg=T.TEXTO_DIM, size=12, bg=T.PANEL_ELEVADO,
             anchor="center").pack(pady=(0, 16))
    fila = tk.Frame(panel, bg=T.PANEL_ELEVADO)
    fila.pack()
    cancelar = _boton_modal(fila, "CANCELAR", on_cancelar)
    cancelar.pack(side="left", padx=T.escalar(6))
    salir = _boton_modal(fila, "SALIR", on_confirmar, danger=True)
    salir.pack(side="left", padx=T.escalar(6))
    panel.place(relx=0.5, rely=0.5, anchor="center")
    return panel, [cancelar, salir]


def vista_modal_opciones(root, prog: ProgresoCampania, on_sonido=None,
                         on_escala=None, on_completa=None, on_anim=None,
                         on_cerrar=None, con_admin: bool = False,
                         pagina_inicial: int = 0, on_reset_arena=None,
                         on_reset_progreso=None, rutas: dict | None = None,
                         on_cambiar_pagina=None):
    """Modal único de ajustes, paginado si tiene administración del lab.

    Páginas: 0=Preferencias (sonido, escala UI global, pantalla completa,
    animaciones) y 1=Laboratorio (resets y rutas), esta última solo con
    `con_admin=True`. Devuelve (overlay, botones de la página inicial,
    botones por página). Cada toggle se actualiza con el valor que
    devuelve su callback.
    """
    panel = _panel_modal(root)
    etiqueta(panel, "OPCIONES", fg=T.ACCENT, size=18, bold=True,
             bg=T.PANEL_ELEVADO, anchor="center").pack(pady=(0, 12))

    # Pestañas de paginación (solo con admin) + contenedor de páginas.
    tab_pref = tab_lab = lbl_indicador = None
    if con_admin:
        fila_tabs = tk.Frame(panel, bg=T.PANEL_ELEVADO)
        fila_tabs.pack(fill="x", pady=(0, T.escalar(8)))
        tab_pref = _boton_modal(fila_tabs, "PREFERENCIAS", lambda: _mostrar(0))
        tab_pref.pack(side="left", padx=(0, T.escalar(6)))
        tab_lab = _boton_modal(fila_tabs, "LABORATORIO", lambda: _mostrar(1))
        tab_lab.pack(side="left")
        lbl_indicador = etiqueta(fila_tabs, "1/2", fg=T.TEXTO_DIM,
                                 bg=T.PANEL_ELEVADO)
        lbl_indicador.pack(side="right")

    contenedor = tk.Frame(panel, bg=T.PANEL_ELEVADO)
    contenedor.pack(fill="x")
    pagina1 = tk.Frame(contenedor, bg=T.PANEL_ELEVADO)
    paginas_frames = [pagina1]
    pagina2 = None
    if con_admin:
        pagina2 = tk.Frame(contenedor, bg=T.PANEL_ELEVADO)
        paginas_frames.append(pagina2)

    def fila_toggle(texto: str, activo: bool, comando, padre):
        fila = tk.Frame(padre, bg=T.PANEL_ELEVADO)
        fila.pack(fill="x", pady=T.escalar(3))
        etiqueta(fila, texto, bg=T.PANEL_ELEVADO).pack(side="left", anchor="w")
        b = _boton_modal(fila, "ON" if activo else "OFF", None)
        b.pack(side="right")

        def _al_pulsar(b=b, comando=comando):
            if comando:
                nuevo = comando()
                b.config(text="ON" if nuevo else "OFF")

        b.config(command=_al_pulsar)
        return b

    b_sonido = fila_toggle("SONIDO", prog.sonido, on_sonido, pagina1)

    fila_esc = tk.Frame(pagina1, bg=T.PANEL_ELEVADO)
    fila_esc.pack(fill="x", pady=T.escalar(3))
    etiqueta(fila_esc, "ESCALA UI", bg=T.PANEL_ELEVADO).pack(side="left", anchor="w")
    lbl_valor = etiqueta(fila_esc, f"{round(prog.ui_scale * 100)}%",
                         bg=T.PANEL_ELEVADO, bold=True)
    lbl_valor.pack(side="right", padx=T.escalar(6))

    def _escala(delta: float):
        def _cb():
            if on_escala:
                nuevo = on_escala(delta)
                lbl_valor.config(text=f"{round(nuevo * 100)}%")
        return _cb

    b_menos = _boton_modal(fila_esc, "−", _escala(-0.05))
    b_menos.config(width=3)
    b_menos.pack(side="right")
    b_mas = _boton_modal(fila_esc, "+", _escala(0.05))
    b_mas.config(width=3)
    b_mas.pack(side="right", padx=(0, T.escalar(4)))

    b_completa = fila_toggle("PANTALLA COMPLETA", prog.pantalla_completa,
                             on_completa, pagina1)
    b_anim = fila_toggle("ANIMACIONES", prog.anim, on_anim, pagina1)

    b_reset_arena = b_reset_progreso = None
    if con_admin and pagina2 is not None:
        etiqueta(pagina2, "Administración del laboratorio", fg=T.TEXTO_DIM,
                 bg=T.PANEL_ELEVADO).pack(anchor="w", pady=(0, T.escalar(6)))
        fila_resets = tk.Frame(pagina2, bg=T.PANEL_ELEVADO)
        fila_resets.pack(fill="x", pady=T.escalar(3))
        b_reset_arena = _boton_modal(fila_resets, "RESET ARENA", on_reset_arena)
        b_reset_arena.pack(side="left", padx=(0, T.escalar(6)))
        b_reset_progreso = _boton_modal(fila_resets, "RESET PROGRESO",
                                        on_reset_progreso, danger=True)
        b_reset_progreso.pack(side="left")
        if rutas:
            etiqueta(pagina2, "RUTAS ACTIVAS", fg=T.TEXTO_DIM, size=11,
                     bg=T.PANEL_ELEVADO).pack(anchor="w", pady=(T.escalar(10), 2))
            for clave in ("lab_dir", "logs_dir", "samples_dir"):
                if clave in rutas:
                    etiqueta(pagina2, f"{clave}: {rutas[clave]}", fg=T.TEXTO_DIM,
                             size=10, bg=T.PANEL_ELEVADO,
                             wraplength=900).pack(fill="x", anchor="w")

    cerrar = _boton_modal(panel, "CERRAR", on_cerrar, principal=True)
    cerrar.pack(pady=(T.escalar(12), 0))

    tabs = [tab_pref, tab_lab] if con_admin else []
    pagina1_botones = [b for b in tabs if b is not None] + [
        b_sonido, b_menos, b_mas, b_completa, b_anim, cerrar]
    botones_por_pagina = [pagina1_botones]
    if con_admin:
        pagina2_botones = [b for b in tabs if b is not None] + [
            b for b in (b_reset_arena, b_reset_progreso) if b is not None] + [cerrar]
        botones_por_pagina.append(pagina2_botones)

    construyendo = [True]

    def _mostrar(idx: int) -> None:
        for f in paginas_frames:
            f.pack_forget()
        paginas_frames[idx].pack(fill="x")
        if lbl_indicador is not None:
            lbl_indicador.config(text=f"{idx + 1}/{len(paginas_frames)}")
        if not construyendo[0] and on_cambiar_pagina is not None:
            on_cambiar_pagina(idx, botones_por_pagina[idx])

    inicial = pagina_inicial if 0 <= pagina_inicial < len(paginas_frames) else 0
    _mostrar(inicial)
    construyendo[0] = False
    panel.place(relx=0.5, rely=0.5, anchor="center")
    return panel, botones_por_pagina[inicial], botones_por_pagina


def foto(parent: tk.Widget, ruta_relativa: str, objetivo: int = 28) -> tk.Label:
    """Label con imagen `PhotoImage` reducida por subsample entero (sin PIL)."""
    ruta = os.path.join(base_recursos(), "assets", ruta_relativa)
    lbl = tk.Label(parent, bg=parent.cget("bg"))
    if os.path.isfile(ruta):
        try:
            img = tk.PhotoImage(file=ruta)
            factor = max(1, -(-max(img.width(), img.height()) // max(1, objetivo)))
            if factor > 1:
                img = img.subsample(factor, factor)
            lbl.config(image=img)
            lbl.image = img  # type: ignore[attr-defined] - retener referencia
        except tk.TclError:
            lbl.config(text="·", fg=T.TEXTO_DIM, font=T.fuente(12))
    else:
        lbl.config(text="·", fg=T.TEXTO_DIM, font=T.fuente(12))
    return lbl


def _pct(p: ProgresoCampania, slugs: list[str]) -> int:
    return p.porcentaje_mundo(slugs)


# ── Vistas del laboratorio ───────────────────────────────────────────────

def vista_tutorial(parent) -> None:
    limpiar(parent)
    pasos = [
        ("[1] Elige un módulo — MENÚ → mapa de su mundo → IR.", T.AMARILLO),
        ("[2] LUCHAR — combate por turnos contra el bicho: ATACAR con la "
         "defensa real, ANALIZAR para ver su debilidad, PARCHEAR para "
         "restaurar la arena y CAPTURAR cuando esté debilitado.", T.ROJO),
        ("[3] MINIJUEGOS — desafíos de preguntas por módulo; aprobarlos "
         "cuenta como jefe vencido en la campaña.", T.NARANJA),
        ("[4] JEFES Y PANTEÓN — repite jefes vencidos y, al completar un "
         "mundo, desata la avalancha del Panteón.", T.VERDE),
    ]
    titulo(parent, "CÓMO JUGAR")
    card = tarjeta(parent)
    etiqueta(card, "Bienvenido! Este laboratorio te permite enfrentar 14 tipos "
                   "de amenazas de forma segura en un entorno aislado. "
                   "La simulación y la defensa corren dentro del combate.",
             bg=T.BG_CARD, wraplength=900).pack(fill="x")
    etiqueta(parent, "FLUJO DE JUEGO", bold=True).pack(fill="x", pady=(10, 4))
    for paso, color in pasos:
        card = tarjeta(parent)
        etiqueta(card, paso, fg=color, bold=True, bg=T.BG_CARD,
                 wraplength=900).pack(fill="x")
    etiqueta(parent, "La GUÍA de cada módulo (botón GUÍA) explica la amenaza "
                     "con su README completo a pantalla entera.",
             fg=T.TEXTO_DIM, wraplength=900).pack(fill="x", pady=(8, 0))
    etiqueta(parent, "Los módulos están ordenados por control CIS (2 → 15) para "
                     "facilitar el aprendizaje progresivo de los estándares.",
             fg=T.TEXTO_DIM, wraplength=900).pack(fill="x", pady=(8, 0))


def vista_modulo(parent, servicio: ServicioLaboratorio, slug: str) -> None:
    limpiar(parent)
    m = servicio.modulo(slug)
    titulo(parent, "INFORMACIÓN DEL MÓDULO")
    card = tarjeta(parent)
    etiqueta(card, "PILAR CIA", fg=T.TEXTO_DIM, size=11, bg=T.BG_CARD).pack(anchor="w")
    etiqueta(card, m.cia, fg=T.COLOR_CIA.get(m.cia, T.TEXTO), size=16,
             bold=True, bg=T.BG_CARD).pack(anchor="w")
    etiqueta(parent, "ARCHIVOS DEL MÓDULO", bold=True).pack(fill="x", pady=(10, 4))
    for etiqueta_txt, rel in [
        (f"Simulación: {m.script}", os.path.join("modulos", slug, m.script)),
        (f"Defensa:    {m.defensa}", os.path.join("modulos", slug, m.defensa)),
        ("Guía (README.md)", os.path.join("modulos", slug, "README.md")),
    ]:
        existe = servicio.existe_recurso(rel)
        card = tarjeta(parent)
        etiqueta(card, f"{'[OK]' if existe else '[--]'}  {etiqueta_txt}",
                 fg=T.VERDE if existe else T.ROJO, bold=True, bg=T.BG_CARD).pack(anchor="w")
    if m.url:
        etiqueta(parent, "REFERENCIA", bold=True).pack(fill="x", pady=(10, 4))
        boton(parent, m.url, lambda: webbrowser.open(m.url), fg=T.ACCENT,
              bg=T.BG_CARD, side="left")


def vista_guia(parent, markdown_texto: str, on_volver=None) -> None:
    """Guía nativa Tk a pantalla completa: índice (Listbox) + Text por sección.

    Sin motor Markdown: solo títulos/código/negrita básicos vía tags del
    propio Text, e imágenes como marcador con su ruta (PhotoImage no lee SVG/JPG).
    """
    limpiar(parent)
    if on_volver is not None:
        boton(parent, "VOLVER", on_volver, fg=T.ACCENT, side="left")
    if not (markdown_texto or "").strip():
        etiqueta(parent, "Este módulo no tiene guía disponible.",
                 fg=T.TEXTO_DIM).pack(anchor="w", padx=10, pady=10)
        return
    secciones = md.extraer_secciones(markdown_texto)
    frame = tk.Frame(parent, bg=T.BG_CARD)
    frame.pack(fill="both", expand=True)
    scroll_lista = CyberScrollbar(frame)
    lista = tk.Listbox(frame, width=30, bg=T.BG_PANEL, fg=T.TEXTO,
                       font=T.fuente(11), selectbackground=T.BG_HOVER,
                       selectforeground=T.TEXTO, activestyle="none",
                       highlightthickness=0, yscrollcommand=scroll_lista.set)
    lista.pack(side="left", fill="y", padx=(0, 6))
    scroll_lista.pack(side="left", fill="y")
    for titulo_sec, _cuerpo in secciones:
        lista.insert("end", titulo_sec)
    scroll_lista.fijar_comando(lista.yview)
    scroll_lista.vincular_objetivo(lista)
    scroll = CyberScrollbar(frame)
    scroll.pack(side="right", fill="y")
    texto = tk.Text(frame, wrap="word", bg=T.BG_CARD, fg=T.TEXTO,
                    font=T.fuente(12), insertbackground=T.TEXTO,
                    selectbackground=T.BG_HOVER, padx=12, pady=10,
                    yscrollcommand=scroll.set)
    texto.pack(side="left", fill="both", expand=True)
    scroll.fijar_comando(texto.yview)
    scroll.vincular_objetivo(texto)

    def _mostrar(_evento=None):
        indices = lista.curselection()
        if not indices:
            return
        md.llenar_texto(texto, secciones[indices[0]][1])
        texto.yview_moveto(0)

    lista.bind("<<ListboxSelect>>", _mostrar)
    lista.selection_set(0)
    _mostrar()


# ── Vistas de juego / campaña ────────────────────────────────────────────

def vista_menu(parent, servicio: ServicioLaboratorio, prog: ProgresoCampania,
               siguiente: str, on_jugar=None, on_mapa=None,
               on_minijuegos=None) -> None:
    limpiar(parent)
    titulo(parent, "MENÚ")
    card = tarjeta(parent)
    etiqueta(card, "Todo lo que rompas vive en directorio_pruebas/ y se "
                   "restaura solo. Juega sin miedo.",
             bg=T.BG_CARD, wraplength=900).pack(fill="x")
    m = servicio.modulo(siguiente)
    fila = tarjeta(parent)
    etiqueta(fila, f"CONTINUAR: {m.alias} ({siguiente})", bold=True,
             bg=T.BG_CARD).pack(side="left", expand=True, anchor="w")
    boton(fila, "JUGAR", on_jugar, fg=T.TEXTO_SOBRE_NEON, bg=T.ACCENT, side="right")
    fila_mini = tarjeta(parent)
    etiqueta(fila_mini, "MINIJUEGOS — desafíos por módulo", bold=True,
             bg=T.BG_CARD).pack(side="left", expand=True, anchor="w")
    boton(fila_mini, "MINIJUEGOS", on_minijuegos, fg=T.NARANJA,
          bg=T.BG_CARD, side="right")
    fila_mundos = tk.Frame(parent, bg=T.BG)
    fila_mundos.pack(fill="x", pady=8)
    for mundo, slugs in servicio.catalogo.modulos_por_mundo().items():
        card = tarjeta(fila_mundos)
        card.pack(side="left", expand=True, fill="both", padx=4)
        etiqueta(card, mundo.upper(), fg=T.TEXTO_DIM, size=11, bg=T.BG_CARD).pack(anchor="w")
        etiqueta(card, f"{_pct(prog, slugs)}%", size=26, bold=True,
                 bg=T.BG_CARD).pack(anchor="w")
        boton(card, "MAPA", (lambda mw=mundo: on_mapa(mw)) if on_mapa else None,
              fg=T.ACCENT, side="left")


def vista_mapa(parent, servicio: ServicioLaboratorio, prog: ProgresoCampania,
               mundo: str, on_capitulo=None) -> None:
    limpiar(parent)
    titulo(parent, f"HISTORIA: {mundo.upper()}")
    for slug in servicio.catalogo.modulos_por_mundo()[mundo]:
        m = servicio.modulo(slug)
        mj = prog.minijefe.get(slug, {})
        if mj.get("ok"):
            es_sombra = slug in prog.sombra
            marca = "[SOMBRA]" if es_sombra else "[OK]"
            color = T.MORADO if es_sombra else T.VERDE
            titulo_fila, salon = f"{marca}  {m.alias}  ({slug})", m.salon
        else:
            marca, color = "[···]", T.TEXTO
            titulo_fila, salon = f"{marca}  {m.alias}  ({slug})", m.salon
        fila = tarjeta(parent)
        etiqueta(fila, titulo_fila, fg=color, bold=True,
                 bg=T.BG_CARD).pack(side="left", expand=True, anchor="w")
        etiqueta(fila, salon, fg=T.TEXTO_DIM, size=11, bg=T.BG_CARD).pack(side="left")
        boton(fila, "IR", (lambda s=slug: on_capitulo(s)) if on_capitulo else None,
              fg=T.ACCENT, side="right")


def vista_minijuegos(parent, servicio: ServicioLaboratorio, prog: ProgresoCampania,
                     on_jugar=None) -> None:
    """Sección MINIJUEGOS: un desafío por módulo, agrupado por mundo.

    Hoy el único minijuego es el quiz de preguntas; aprobarlo cuenta como
    jefe vencido (mismo `_al_cerrar_quiz` que el resto de la campaña).
    """
    limpiar(parent)
    titulo(parent, "MINIJUEGOS")
    card = tarjeta(parent)
    etiqueta(card, "Desafíos cortos por módulo. Aprueba el desafío para "
                   "marcar el jefe como vencido.",
             bg=T.BG_CARD, wraplength=900).pack(fill="x")
    for mundo, slugs in servicio.catalogo.modulos_por_mundo().items():
        card = tarjeta(parent)
        etiqueta(card, mundo.upper(), fg=T.TEXTO_DIM, size=11,
                 bg=T.BG_CARD).pack(anchor="w")
        for slug in slugs:
            m = servicio.modulo(slug)
            mj = prog.minijefe.get(slug, {})
            if mj.get("ok"):
                marca, color = ("[SOMBRA]" if slug in prog.sombra else "[OK]"), \
                    (T.MORADO if slug in prog.sombra else T.VERDE)
            else:
                marca, color = "[···]", T.TEXTO
            fila = tk.Frame(card, bg=T.BG_CARD)
            fila.pack(fill="x", pady=2)
            etiqueta(fila, f"{marca}  {m.alias}  ({slug})", fg=color, bold=True,
                     bg=T.BG_CARD).pack(side="left", expand=True, anchor="w")
            boton(fila, "JUGAR", (lambda s=slug: on_jugar(s)) if on_jugar else None,
                  fg=T.NARANJA, bg=T.BG_CARD, side="right")


def vista_jefes(parent, servicio: ServicioLaboratorio, prog: ProgresoCampania,
                on_rejugar=None, on_panteon=None) -> None:
    limpiar(parent)
    titulo(parent, "JEFES Y PANTEÓN")
    mundos = servicio.catalogo.modulos_por_mundo()
    hay = False
    for mundo, slugs in mundos.items():
        sup = [s for s in slugs if prog.minijefe.get(s, {}).get("ok")]
        if not sup:
            continue
        hay = True
        card = tarjeta(parent)
        etiqueta(card, mundo.upper(), bold=True, bg=T.BG_CARD).pack(anchor="w")
        for slug in sup:
            fila = tk.Frame(card, bg=T.BG_CARD)
            fila.pack(fill="x", pady=2)
            estrella = "SOMBRA" if slug in prog.sombra else "vencido"
            etiqueta(fila, f"{servicio.modulo(slug).alias} — {estrella}",
                     bg=T.BG_CARD).pack(side="left", expand=True, anchor="w")
            boton(fila, "REJUGAR", (lambda s=slug: on_rejugar(s)) if on_rejugar else None,
                  fg=T.ACCENT, side="right")
    for mundo, slugs in mundos.items():
        pct = _pct(prog, slugs)
        listo = pct == 100
        fila = tarjeta(parent)
        etiqueta(fila, f"{'PANTEÓN' if listo else 'PANTEÓN ???'} — {mundo} ({pct}%)",
                 bold=True, bg=T.BG_CARD).pack(side="left", expand=True, anchor="w")
        b = boton(fila, "INICIAR", (lambda mw=mundo: on_panteon(mw)) if on_panteon else None,
                  fg=T.TEXTO_SOBRE_NEON, bg=T.ROJO, side="right")
        if not listo:
            b.config(state="disabled")
    if not hay:
        card = tarjeta(parent)
        etiqueta(card, "Aún no vences ningún jefe. Completa capítulos desde el mapa.",
                 bg=T.BG_CARD).pack(anchor="w")


def vista_combate(parent, servicio: ServicioLaboratorio, slug: str,
                  heroe_hp: int, enemigo_hp: int, bitacora: list[str],
                  terminado: str | None, on_atacar=None, on_analizar=None,
                  on_parchar=None, on_capturar=None,
                  telemetria: dict | None = None) -> None:
    limpiar(parent)
    m = servicio.modulo(slug)
    titulo(parent, f"COMBATE: {m.alias} ({slug})")
    estilo = ttk.Style(parent)
    for nombre, color in (("Rival", T.ROJO), ("Heroe", T.VERDE)):
        try:
            estilo.configure(f"{nombre}.Horizontal.TProgressbar",
                             troughcolor=T.BG_HOVER, background=color, borderwidth=0)
        except tk.TclError:
            pass
    card = tarjeta(parent)
    etiqueta(card, f"RIVAL — {enemigo_hp}%", fg=T.ROJO, size=11, bg=T.BG_CARD).pack(anchor="w")
    ttk.Progressbar(card, value=max(0, min(100, enemigo_hp)), maximum=100,
                    style="Rival.Horizontal.TProgressbar").pack(fill="x", pady=(2, 8))
    etiqueta(card, f"HÉROE (integridad arena) — {heroe_hp}%", fg=T.VERDE,
             size=11, bg=T.BG_CARD).pack(anchor="w")
    ttk.Progressbar(card, value=max(0, min(100, heroe_hp)), maximum=100,
                    style="Heroe.Horizontal.TProgressbar").pack(fill="x", pady=2)

    if telemetria:
        card = tarjeta(parent)
        etiqueta(card,
                 f"TELEMETRÍA · TURNO {telemetria['turno']}",
                 fg=T.AMARILLO, bold=True, bg=T.BG_CARD).pack(anchor="w")
        etiqueta(card,
                 f"Archivos comprometidos: {telemetria['archivos']}/{telemetria['total']} · "
                 f"Artefactos del bicho: {telemetria['artefactos']} · "
                 f"Persistencia activa: {'SÍ' if telemetria['persistencia'] else 'no'} · "
                 f"Ruido de red: {telemetria['ruido']}%",
                 fg=T.TEXTO_DIM, bg=T.BG_CARD, wraplength=900).pack(fill="x", pady=(2, 0))

    fin = terminado is not None
    fila = tk.Frame(parent, bg=T.BG)
    fila.pack(fill="x", pady=6)
    b = boton(fila, "ATACAR", on_atacar, fg=T.TEXTO_SOBRE_NEON, bg=T.ROJO)
    if fin:
        b.config(state="disabled")
    b = boton(fila, "ANALIZAR", on_analizar, fg=T.AZUL)
    if fin:
        b.config(state="disabled")
    b = boton(fila, "PARCHEAR", on_parchar, fg=T.VERDE)
    if fin:
        b.config(state="disabled")
    b = boton(fila, "CAPTURAR", on_capturar, fg=T.MORADO)
    if fin or enemigo_hp >= 20:
        b.config(state="disabled")

    caja = tk.Frame(parent, bg=T.BG_CONSOLA, padx=10, pady=8)
    caja.pack(fill="x", pady=4)
    lineas = bitacora[-8:] or ["El bicho emerge... elige tu movimiento."]
    for linea in lineas:
        etiqueta(caja, linea, fg=T.TEXTO_CONSOLA, size=11, bg=T.BG_CONSOLA,
                 wraplength=1000).pack(fill="x", anchor="w")


def vista_portada(parent, servicio: ServicioLaboratorio, siguiente: str,
                  on_jugar=None, on_como=None, on_opciones=None,
                  on_salir=None) -> list[tk.Button]:
    """Portada sobre `EasmlBgCanvas`: panel central glass simulado.

    `parent` es el Canvas de fondo (ver `fondo.py`): el panel va con
    `place` y se re-crea en cada visita sin tocar la imagen de fondo.
    Devuelve los botones en orden de navegación (foco ↑↓/Tab).
    """
    limpiar(parent)
    m = servicio.modulo(siguiente)
    panel = tk.Frame(parent, bg=T.PANEL_ELEVADO, highlightthickness=2,
                     highlightbackground=T.BORDE_CIAN,
                     padx=T.escalar(56), pady=T.escalar(40))
    panel.place(relx=0.5, rely=0.5, anchor="center")
    etiqueta(panel, "EASML", fg=T.ACCENT, size=64, bold=True,
             bg=T.PANEL_ELEVADO, anchor="center").pack()
    etiqueta(panel, "LABORATORIO-JUEGO EDUCATIVO DE CIBERSEGURIDAD",
             fg=T.TEXTO_DIM, size=14, bg=T.PANEL_ELEVADO, anchor="center").pack()
    etiqueta(panel, "100% simulado: nada sale de directorio_pruebas/",
             fg=T.AMARILLO, size=13, bg=T.PANEL_ELEVADO,
             anchor="center").pack(pady=(6, 18))
    def boton_portada(texto, comando, principal=False):
        # Mismo ancho/alto para los cuatro: `width=` en caracteres varía con
        # la fuente (el CTA se veía más ancho), así que se iguala con fill="x".
        b = tk.Button(panel, text=texto, command=comando,
                      fg=T.TEXTO_SOBRE_NEON if principal else T.MORADO,
                      bg=T.ACCENT if principal else T.PANEL_ELEVADO,
                      font=T.fuente(13, True),
                      relief="flat", cursor="hand2",
                      padx=T.escalar(22), pady=T.escalar(9),
                      highlightthickness=2,
                      highlightbackground=T.MORADO)
        b._principal = principal  # type: ignore[attr-defined]
        b._danger = False  # type: ignore[attr-defined]
        b.pack(fill="x", pady=(0, T.escalar(10)))
        return b

    botones = [
        boton_portada(f"JUGAR: {m.alias}", on_jugar, principal=True),
        boton_portada("CÓMO JUGAR", on_como),
        boton_portada("OPCIONES", on_opciones),
        boton_portada("SALIR", on_salir),
    ]
    pie = "v1.0.1B"
    if hasattr(parent, "fijar_pie"):
        parent.fijar_pie(pie)
    else:  # parent genérico (tests): pie como etiqueta inferior
        etiqueta(parent, pie, fg=T.TEXTO_DIM, size=11,
                 anchor="center").pack(side="bottom", pady=8)
    return botones
