"""Ventana principal Tk de la aplicación.

Layout: portada | sidebar (Panel/Jugar/historias/Jefes/Ajustes/Tutorial/Menú)
+ header | contenido | botonera Setup/Simular/Defensa/Luchar/Clean/Guía/Juego
| consola. Los scripts corren en hilos vía `app.adaptadores.proceso`; sus
eventos vuelven por una cola que `after()` drena en el hilo de Tk (nunca se
tocan widgets desde hilos trabajadores).
"""

import os
import queue
import threading
import tkinter as tk

from app.adaptadores.fabrica import crear_servicio
from app.adaptadores.sonido import ReproductorSonido
from app.adaptadores.tk import theme as T
from app.adaptadores.tk import views as V
from app.adaptadores.tk.fondo import EasmlBgCanvas
from app.adaptadores.tk.scrollbar import CyberScrollbar
from app.adaptadores.tk.desafio import construir_dialogo
from app.aplicacion.puertos import Evento
from app.aplicacion.servicios import ServicioLaboratorio
from app.dominio.combate import Combate
from app.dominio.quiz import DESAFIOS_POR_MODULO
from modulos.common.paths import base_recursos
from modulos.common.utils import is_lab_ready


class _FotoCache:
    """PhotoImage con subsample entero, cacheada por ruta+objetivo."""

    def __init__(self):
        self._cache: dict[tuple[str, int], tk.PhotoImage] = {}

    def obtener(self, ruta_relativa: str, objetivo: int = 28) -> tk.PhotoImage | None:
        clave = (ruta_relativa, objetivo)
        if clave in self._cache:
            return self._cache[clave]
        ruta = os.path.join(base_recursos(), "assets", ruta_relativa)
        if not os.path.isfile(ruta):
            return None
        try:
            img = tk.PhotoImage(file=ruta)
        except tk.TclError:
            return None
        factor = max(1, -(-max(img.width(), img.height()) // max(1, objetivo)))
        if factor > 1:
            img = img.subsample(factor, factor)
        self._cache[clave] = img
        return img


class LaboratorioGUI(tk.Tk):
    def __init__(self, servicio: ServicioLaboratorio | None = None):
        super().__init__()
        self.title("E.A.S.M.L — Laboratorio Educativo de Malware")
        self.geometry("1280x800")
        self.minsize(960, 600)
        self.config(bg=T.BG)

        self.servicio = servicio or crear_servicio()
        self.catalogo = self.servicio.catalogo
        self.vista = "menu"
        self.modulo_idx: int | None = None
        self.mapa_mundo: str | None = None
        self.combate: Combate | None = None
        self.ejecutando = False
        self.prog = self.servicio.repo.cargar()
        # Ajustes persistidos se aplican antes de construir/pintar la portada.
        T.fijar_escala(self.prog.ui_scale)
        self.geometry(f"{T.escalar(1280)}x{T.escalar(800)}")
        self.minsize(T.escalar(960), T.escalar(600))
        self.mundos = self.catalogo.modulos_por_mundo()
        self.campana = self.catalogo.orden_campana()
        self.slug_por_idx = {i: m.slug for i, m in enumerate(self.catalogo.modulos)}
        self.idx_por_slug = {m.slug: i for i, m in enumerate(self.catalogo.modulos)}
        self._cola: queue.Queue = queue.Queue()
        self._fotos = _FotoCache()
        self.reproductor_sonido = ReproductorSonido()
        self._botones_portada: list[tk.Button] = []
        self._foco_botones: list[tk.Button] = []
        self._foco_activo: int = 0
        self._activa_previa: int = 0
        self._modal: tk.Frame | None = None
        self._modal_paginas: list[list[tk.Button]] | None = None
        self._foco_previa_lista: list[tk.Button] = []
        self._panel_oculto: tk.Frame | None = None
        self._panel_place: dict | None = None
        self._escala_cambiada: bool = False
        self._transicion_job: str | None = None

        self._construir()
        self.mostrar_portada()
        if self.prog.pantalla_completa:
            try:
                self.attributes("-fullscreen", True)
            except tk.TclError:
                pass
        self.after(50, self._drenar_cola)
        self.bind("<Destroy>", self._al_destruir)

    def _al_destruir(self, evento=None) -> None:
        if getattr(evento, "widget", None) is self:
            self.reproductor_sonido.cerrar()

    # ── Construcción ───────────────────────────────────────────────────
    def _construir(self):
        # Portada (a pantalla completa hasta entrar): Canvas con fondo
        # pre-renderizado en Pillow; el panel central va encima con place.
        self.portada = EasmlBgCanvas(self)
        self.portada.pack(fill="both", expand=True)

        # Laboratorio principal
        self.lab = tk.Frame(self, bg=T.BG)
        self._sidebar = tk.Frame(self.lab, bg=T.BG_PANEL, width=240)
        self._sidebar.pack(side="left", fill="y")
        self._sidebar.pack_propagate(False)
        self._construir_sidebar()

        derecha = tk.Frame(self.lab, bg=T.BG)
        derecha.pack(side="left", fill="both", expand=True)

        header = tk.Frame(derecha, bg=T.BG_PANEL, pady=8, padx=10)
        header.pack(fill="x")
        self._lbl_icono_cia = tk.Label(header, bg=T.BG_PANEL)
        self._lbl_icono_cia.pack(side="left", padx=(0, 8))
        self._lbl_nombre = tk.Label(header, text="MENÚ", font=T.fuente(16, True),
                                    fg=T.ACCENT, bg=T.BG_PANEL, anchor="w")
        self._lbl_nombre.pack(side="left", expand=True, fill="x")
        self._lbl_cis = tk.Label(header, text="", font=T.fuente(12),
                                 fg=T.TEXTO_DIM, bg=T.BG_PANEL, anchor="e")
        self._lbl_cis.pack(side="left")

        # Contenido con scroll vertical propio
        contenido_wrap = tk.Frame(derecha, bg=T.BG)
        self._contenido_wrap = contenido_wrap
        contenido_wrap.pack(fill="both", expand=True, padx=8, pady=4)
        scroll_c = CyberScrollbar(contenido_wrap)
        scroll_c.pack(side="right", fill="y")
        self._canvas = tk.Canvas(contenido_wrap, bg=T.BG, highlightthickness=0,
                                 yscrollcommand=scroll_c.set)
        self._canvas.pack(side="left", fill="both", expand=True)
        scroll_c.fijar_comando(self._canvas.yview)
        scroll_c.vincular_objetivo(self._canvas)
        self.contenido = tk.Frame(self._canvas, bg=T.BG)
        self._canvas.create_window((0, 0), window=self.contenido, anchor="nw")
        self.contenido.bind("<Configure>",
                            lambda e: self._canvas.configure(
                                scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>",
                          lambda e: self._canvas.itemconfig(
                              1, width=e.width))

        # Acciones del módulo: LUCHAR (combate) y GUÍA (vista completa).
        # El flujo legacy Setup/Simular/Defensa/Clean ya no se expone: los
        # scripts siguen como motor interno del combate (ver acc_luchar).
        acciones_wrap = tk.Frame(derecha, bg=T.BG_PANEL, highlightthickness=1,
                                 highlightbackground=T.BORDE,
                                 padx=T.escalar(6), pady=T.escalar(4))
        acciones_wrap.pack(fill="x", padx=8, pady=(2, 4))
        self._btn_accion: dict[str, tk.Button] = {}
        # Historial de consola acotado: para no acumular sin límite las
        # líneas de varios scripts que corren seguidos.
        self._n_lineas: int = 0
        for col in range(2):
            acciones_wrap.grid_columnconfigure(col, weight=1)
        for col, (nombre, texto, color, handler) in enumerate([
            ("luchar", "LUCHAR", T.ROJO, self.acc_luchar),
            ("guia", "GUÍA", T.MORADO, self.acc_guia),
        ]):
            b = tk.Button(acciones_wrap, text=texto, width=9,
                          font=T.fuente(12, True),
                          fg=color, bg=T.BG_PANEL, activebackground=T.BG_HOVER,
                          relief="flat", cursor="hand2",
                          padx=T.escalar(10), pady=T.escalar(3),
                          highlightthickness=1, highlightbackground=T.BORDE,
                          command=handler)
            b.grid(row=0, column=col, sticky="ew", padx=2, pady=1)
            self._btn_accion[nombre] = b

        consola_cab = tk.Frame(derecha, bg=T.BG)
        consola_cab.pack(fill="x", padx=8)
        tk.Label(consola_cab, text="CONSOLA", fg=T.TEXTO_DIM,
                 font=T.fuente(11), bg=T.BG, anchor="w").pack(side="left", expand=True, fill="x")
        tk.Button(consola_cab, text="LIMPIAR", font=T.fuente(10, True),
                  fg=T.TEXTO_DIM, bg=T.BG_PANEL, relief="flat", cursor="hand2",
                  padx=8, pady=1, command=self._limpiar_consola,
                  ).pack(side="right", padx=(0, 2))
        caja = tk.Frame(derecha, bg=T.BG_CONSOLA)
        caja.pack(fill="x", padx=8, pady=(2, 8))
        scroll_log = CyberScrollbar(caja)
        scroll_log.pack(side="right", fill="y")
        self.consola = tk.Text(caja, height=5, wrap="word", bg=T.BG_CONSOLA,
                               fg=T.TEXTO_CONSOLA,
                               font=T.fuente(11), insertbackground=T.TEXTO,
                               selectbackground=T.BG_HOVER, padx=6, pady=4,
                               state="normal", yscrollcommand=scroll_log.set)
        self.consola.pack(side="left", fill="both", expand=True)
        self.consola.tag_config("error", foreground=T.ROJO)
        self.consola.config(state="disabled")
        scroll_log.fijar_comando(self.consola.yview)
        scroll_log.vincular_objetivo(self.consola)

    def _pintar_luchar(self) -> None:
        """Marca LUCHAR ✓ si el módulo activo ya fue vencido (quiz aprobado)."""
        botones = getattr(self, "_btn_accion", None)
        if not botones or "luchar" not in botones:
            return
        slug = (self.slug_por_idx[self.modulo_idx]
                if self.modulo_idx is not None else None)
        ganado = bool(slug and self.prog.minijefe.get(slug, {}).get("ok"))
        botones["luchar"].config(text="LUCHAR ✓" if ganado else "LUCHAR",
                                  bg=T.ROJO, fg=T.TEXTO_SOBRE_NEON,
                                  highlightbackground=T.TEXTO if ganado else T.ROJO)

    def _refrescar_jefe_activo(self) -> None:
        """Único indicador de jefe activo: primer mundo sin completar."""
        if not hasattr(self, "_lbl_jefe_activo"):
            return
        activo = next(
            (m for m, ss in self.mundos.items()
             if not all(self.prog.minijefe.get(s, {}).get("ok") for s in ss)),
            None)
        if activo is None:
            self._lbl_jefe_activo.config(text="PANTEÓN COMPLETO", fg=T.VERDE)
        else:
            ss = self.mundos[activo]
            pct = round(sum(1 for s in ss
                            if self.prog.minijefe.get(s, {}).get("ok")) / len(ss) * 100)
            self._lbl_jefe_activo.config(
                text=f"JEFE ACTIVO · {activo.upper()} {pct}%", fg=T.ROJO)

    def _construir_sidebar(self):
        def btn(texto, color, handler):
            return tk.Button(self._sidebar, text=texto, font=T.fuente(12),
                             fg=color, bg=T.BG_PANEL, activebackground=T.BG_HOVER,
                             relief="flat", anchor="w", padx=10, pady=5,
                             cursor="hand2", command=handler)

        btn("MENÚ", T.CYAN, self.mostrar_menu).pack(fill="x", padx=8, pady=(8, 2))
        btn("JUGAR", T.VERDE, self._ir_siguiente).pack(fill="x", padx=8, pady=2)
        tk.Frame(self._sidebar, bg=T.BORDE, height=1).pack(
            fill="x", padx=8, pady=(6, 4))
        self._lbl_jefe_activo = tk.Label(
            self._sidebar, text="", font=T.fuente(11, True), fg=T.ROJO,
            bg=T.BG_PANEL, anchor="w")
        self._lbl_jefe_activo.pack(fill="x", padx=10, pady=(0, 2))
        btn("JEFES", T.ROJO, self.mostrar_jefes).pack(fill="x", padx=8, pady=2)
        btn("OPCIONES", T.AMARILLO, self.mostrar_opciones).pack(fill="x", padx=8, pady=2)
        btn("CÓMO JUGAR", T.MORADO, self.mostrar_tutorial).pack(fill="x", padx=8, pady=2)
        tk.Frame(self._sidebar, bg=T.BORDE, height=1).pack(
            fill="x", padx=8, pady=(6, 2))
        btn("PORTADA", T.TEXTO_DIM, self.mostrar_portada).pack(fill="x", padx=8, pady=(2, 8))
        # La lista de módulos vive en MENÚ → MAPA (sin acordeón en el sidebar).
        self._refrescar_jefe_activo()

    # ── Consola / cola de eventos ──────────────────────────────────────
    MAX_LINEAS_CONSOLA = 300

    def _limpiar_consola(self):
        self.consola.config(state="normal")
        self.consola.delete("1.0", "end")
        self._n_lineas = 0
        self.consola.config(state="disabled")

    def log(self, linea: str):
        self.consola.config(state="normal")
        tag = "error" if linea.startswith(("[TIMEOUT]", "[ERROR]")) else None
        self._n_lineas += 1
        self.consola.insert("end", linea + "\n", tag)
        if self._n_lineas > self.MAX_LINEAS_CONSOLA:
            # Conserva solo las últimas MAX_LINEAS_CONSOLA.
            exceder = self._n_lineas - self.MAX_LINEAS_CONSOLA
            self._n_lineas -= exceder
            self.consola.delete("1.0", f"1.0 + {exceder} lines")
        self.consola.see("end")
        self.consola.config(state="disabled")

    def _on_evento_hilo(self, ev: Evento):
        self._cola.put(ev)

    def _encolar_tarea(self, fn):
        self._cola.put(fn)

    def _drenar_cola(self):
        try:
            while True:
                item = self._cola.get_nowait()
                if callable(item):
                    item()
                elif isinstance(item, Evento):
                    self._aplicar_evento(item)
        except queue.Empty:
            pass
        self.after(50, self._drenar_cola)

    def _aplicar_evento(self, ev: Evento):
        if ev.tipo == "linea":
            self.log(ev.texto)
        elif ev.tipo == "error":
            self.log(ev.texto)
        elif ev.tipo == "fin":
            if ev.codigo == 0:
                self.log(f"[OK] {ev.etiqueta} completado.")
            else:
                self.log(f"[ERROR] {ev.etiqueta} terminó con código {ev.codigo}")
        self.ejecutando = False

    def _trabajo(self, fn, despues=None):
        """Corre `fn` en un hilo; `despues` (opcional) vuelve a la UI por cola."""
        def _hilo():
            fn()
            if despues is not None:
                self._encolar_tarea(despues)
        threading.Thread(target=_hilo, daemon=True).start()

    # ── Acciones de la botonera del módulo ─────────────────────────────
    def acc_guia(self):
        """GUÍA: abre la guía del módulo como vista completa (toggle)."""
        if self.modulo_idx is None:
            return
        if self.vista == "guia":
            self.mostrar_modulo(self.modulo_idx)
        else:
            self.mostrar_guia()

    def acc_luchar(self):
        if self.modulo_idx is None or self.ejecutando:
            return
        slug = self.slug_por_idx[self.modulo_idx]
        self.combate = self.servicio.nuevo_combate(slug)
        c = self.combate
        m = self.catalogo.por_slug(slug)
        c.bitacora.append(f"[{m.alias}] {m.salon}. El bicho emerge en la arena...")
        sim, _de = self.servicio.rutas_scripts(slug)

        def _emerger():
            if not is_lab_ready():
                self.servicio.correr_sync(self.servicio.ruta_setup())
            self.servicio.correr_sync(sim)

        def _tras():
            for linea in c.bitacora:
                self.log(linea)
            self.mostrar_combate()

        self._trabajo(_emerger, _tras)

    # ── Quiz: cierre, sombras, megajefes y panteón ─────────────────────
    def _al_cerrar_quiz(self, slug: str, datos: dict):
        nuevo_cien = self.prog.registrar_minijefe(
            slug, datos["aprobado"], datos["pistas_total"], datos["fallos"],
            datos["correctas"], datos["total"])
        self.servicio.repo.guardar(self.prog)
        if nuevo_cien:
            self.log(f"[SOMBRA] {self.catalogo.por_slug(slug).alias} se une a tu "
                     "equipo. Puedes rejugarlo desde JEFES.")
        for mundo, slugs in self.mundos.items():
            if all(self.prog.minijefe.get(s, {}).get("ok") for s in slugs):
                if not self.prog.megajefe.get(mundo):
                    self.prog.registrar_megajefe(mundo)
                    self.servicio.repo.guardar(self.prog)
                    self.log(f"[MEGAJEFE] Historia {mundo} superada. "
                             "Panteón desbloqueado en JEFES.")
        self._refrescar_jefe_activo()
        self.mostrar_actual()

    def _iniciar_panteon(self, mundo: str):
        cola = [s for s in self.mundos[mundo] if s in DESAFIOS_POR_MODULO]
        if not cola:
            return
        self.log(f"[PANTEÓN] Avalancha {mundo}: {len(cola)} jefes en difícil, sin piedad.")

        def _siguiente(i: int):
            if i >= len(cola):
                self.prog.panteon[mundo] = True
                self.servicio.repo.guardar(self.prog)
                self.log(f"[PANTEÓN] {mundo} superado. Leyenda de la red.")
                self.mostrar_actual()
                return

            def _fin(slug, datos):
                self._al_cerrar_quiz(slug, datos)
                if datos["aprobado"]:
                    self.after(400, lambda: _siguiente(i + 1))
                else:
                    alias = self.catalogo.por_slug(slug).alias
                    self.log(f"[PANTEÓN] Caíste ante {alias}. Reintenta desde JEFES.")

            construir_dialogo(self, cola[i], dificultad_fija="dificil",
                              on_finalizar=_fin)

        _siguiente(0)

    # ── Navegación ─────────────────────────────────────────────────────
    def _header(self, nombre: str, cis: str = "", icono_cia: str | None = None):
        self._lbl_nombre.config(text=nombre)
        self._lbl_cis.config(text=cis)
        if icono_cia:
            img = self._fotos.obtener(T.icono_cia(icono_cia), 24)
            if img is not None:
                self._lbl_icono_cia.config(image=img)
                self._lbl_icono_cia.image = img  # type: ignore[attr-defined]
            self._lbl_icono_cia.pack(side="left", padx=(0, 8))
        else:
            self._lbl_icono_cia.pack_forget()

    def mostrar_menu(self):
        """Vista MENÚ (hub): continuar, mapas por mundo y acceso a Minijuegos."""
        self.vista = "menu"
        self.modulo_idx = None
        self._header("MENÚ")
        siguiente = self.prog.siguiente_capitulo(self.campana)
        V.vista_menu(self.contenido, self.servicio, self.prog, siguiente,
                     on_jugar=lambda: self.mostrar_modulo(
                         self.idx_por_slug[self.prog.siguiente_capitulo(self.campana)]),
                     on_mapa=self.mostrar_mapa,
                     on_minijuegos=self.mostrar_minijuegos)
        self._canvas.yview_moveto(0)

    def mostrar_mapa(self, mundo: str):
        self.vista = "mapa"
        self.mapa_mundo = mundo
        self.modulo_idx = None
        self._header(f"MAPA: {mundo.upper()}")
        V.vista_mapa(self.contenido, self.servicio, self.prog, mundo,
                     on_capitulo=lambda s: self.mostrar_modulo(self.idx_por_slug[s]))
        self._canvas.yview_moveto(0)

    def mostrar_minijuegos(self):
        """Sección MINIJUEGOS: desafíos por módulo (hoy, el quiz de preguntas)."""
        self.vista = "minijuegos"
        self.modulo_idx = None
        self._header("MINIJUEGOS")
        V.vista_minijuegos(self.contenido, self.servicio, self.prog,
                           on_jugar=self._abrir_minijuego)
        self._canvas.yview_moveto(0)

    def _abrir_minijuego(self, slug: str):
        if slug not in DESAFIOS_POR_MODULO:
            self.log(f"[MINIJUEGOS] {slug} no tiene desafíos disponibles.")
            return
        construir_dialogo(self, slug,
                          on_finalizar=lambda s, d: self._al_cerrar_quiz(s, d))

    def mostrar_jefes(self):
        self.vista = "jefes"
        self.modulo_idx = None
        self._header("JEFES Y PANTEÓN")
        V.vista_jefes(self.contenido, self.servicio, self.prog,
                      on_rejugar=lambda s: self.mostrar_modulo(self.idx_por_slug[s]),
                      on_panteon=self._iniciar_panteon)
        self._canvas.yview_moveto(0)

    def mostrar_opciones(self):
        """OPCIONES = el modal único paginado, con sección de laboratorio."""
        self._abrir_modal("opciones", con_admin=True)

    def _reset_arena_trabajo(self) -> None:
        def _trabajo():
            from app.adaptadores.proceso import EjecutorProcesos, lineas_limpias
            salida, _codigo = EjecutorProcesos().ejecutar_crudo(
                self.servicio.ruta_setup(), ("--clean",))
            for linea in lineas_limpias(salida):
                self._encolar_tarea(lambda l=linea: self.log(l))
        self._trabajo(_trabajo)

    def _modal_reset_progreso(self) -> None:
        self.servicio.repo.reset()
        self.prog = self.servicio.repo.cargar()
        T.fijar_escala(self.prog.ui_scale)
        try:
            self.attributes("-fullscreen", self.prog.pantalla_completa)
        except tk.TclError:
            pass
        self._cerrar_modal()
        self.mostrar_actual()

    def mostrar_tutorial(self):
        self.vista = "tutorial"
        self.modulo_idx = None
        self._header("CÓMO JUGAR")
        V.vista_tutorial(self.contenido)
        self._canvas.yview_moveto(0)

    def mostrar_guia(self):
        """Guía del módulo como vista completa (reemplaza al drawer lateral)."""
        if self.modulo_idx is None:
            return
        slug = self.slug_por_idx[self.modulo_idx]
        m = self.catalogo.por_slug(slug)
        md = self.servicio.leer_readme(slug)
        self.vista = "guia"
        self._header(f"GUÍA · {m.alias}", f"{m.cia} · {m.era} · {m.salon}",
                     icono_cia=m.cia)
        V.vista_guia(self.contenido, md or "",
                     on_volver=lambda: self.mostrar_modulo(self.modulo_idx))
        self._canvas.yview_moveto(0)

    def mostrar_modulo(self, idx: int):
        self.vista = "modulo"
        self.modulo_idx = idx
        slug = self.slug_por_idx[idx]
        m = self.catalogo.por_slug(slug)
        self._header(f"  {m.alias} ({slug})",
                     f"{m.cia} · {m.era} · {m.salon}", icono_cia=m.cia)
        V.vista_modulo(self.contenido, self.servicio, slug)
        self._pintar_luchar()
        self._canvas.yview_moveto(0)

    def mostrar_actual(self):
        if self.vista == "tutorial":
            self.mostrar_tutorial()
        elif self.vista == "guia" and self.modulo_idx is not None:
            self.mostrar_guia()
        elif self.vista == "modulo" and self.modulo_idx is not None:
            self.mostrar_modulo(self.modulo_idx)
        elif self.vista == "mapa" and self.mapa_mundo is not None:
            self.mostrar_mapa(self.mapa_mundo)
        elif self.vista == "minijuegos":
            self.mostrar_minijuegos()
        elif self.vista == "jefes":
            self.mostrar_jefes()
        elif self.vista == "combate" and self.combate is not None:
            self.mostrar_combate()
        else:
            self.mostrar_menu()

    def _ir_siguiente(self):
        slug = self.prog.siguiente_capitulo(self.campana)
        self.mostrar_modulo(self.idx_por_slug[slug])

    # ── Combate ────────────────────────────────────────────────────────
    def mostrar_combate(self):
        self.vista = "combate"
        c = self.combate
        assert c is not None
        m = self.catalogo.por_slug(c.slug)
        self._header(f"COMBATE: {m.alias}", m.salon)
        sim, defensa = self.servicio.rutas_scripts(c.slug)

        def _tras_mover():
            for linea in c.bitacora[-4:]:
                self.log(linea)
            self.mostrar_combate()

        def _atacar():
            def _trabajo():
                c.atacar(lambda: self.servicio.correr_sync(defensa))
                if c.terminado is None:
                    c.turno_enemigo(lambda: self.servicio.correr_sync(sim))
            self._trabajo(_trabajo, _tras_mover)

        def _analizar():
            c.analizar()
            self._trabajo(lambda: c.turno_enemigo(
                lambda: self.servicio.correr_sync(sim)), _tras_mover)

        def _parchar():
            def _trabajo():
                c.parchar(lambda: self.servicio.correr_sync(self.servicio.ruta_setup()))
                if c.terminado is None:
                    c.turno_enemigo(lambda: self.servicio.correr_sync(sim))
            self._trabajo(_trabajo, _tras_mover)

        def _capturar():
            if c.capturar():
                self.prog.registrar_minijefe(c.slug, True, 0, 0, 1, 1)
                if c.slug not in self.prog.sombra:
                    self.prog.sombra.append(c.slug)
                self.servicio.repo.guardar(self.prog)
                self.log(f"[SOMBRA] {m.alias} purificado en combate.")
            else:
                self.log(c.bitacora[-1] if c.bitacora else "[CAPTURAR] Falló.")
            self.mostrar_combate()

        V.vista_combate(self.contenido, self.servicio, c.slug, c.heroe_hp,
                        c.enemigo_hp, list(c.bitacora), c.terminado,
                        on_atacar=_atacar, on_analizar=_analizar,
                        on_parchar=_parchar, on_capturar=_capturar,
                        telemetria=c.telemetria())
        self._pintar_luchar()
        self._canvas.yview_moveto(0)

    # ── Portada y foco de menús ────────────────────────────────────────
    # `activeIndex` (`_foco_activo`) es la única fuente de verdad del foco:
    # ratón (<Enter>) y teclado mueven el mismo índice vía `_fijar_foco`.
    def mostrar_portada(self):
        self.vista = "portada"
        era_lab_visible = self.lab.winfo_ismapped()
        if era_lab_visible:
            self.lab.pack_forget()
        self.portada.pack(fill="both", expand=True)
        siguiente = self.prog.siguiente_capitulo(self.campana)
        self._botones_portada = V.vista_portada(
            self.portada, self.servicio, siguiente,
            on_jugar=lambda: (self._entrar(),
                              self.mostrar_modulo(self.idx_por_slug[
                                  self.prog.siguiente_capitulo(self.campana)])),
            on_como=lambda: (self._entrar(), self.mostrar_tutorial()),
            on_opciones=lambda: self._abrir_modal("opciones"),
            on_salir=lambda: self._abrir_modal("salir"))
        self._foco_botones = self._botones_portada
        self._enlazar_foco(self._botones_portada)
        self._fijar_foco(0)

    def _enlazar_foco(self, botones: list[tk.Button]) -> None:
        for i, b in enumerate(botones):
            b.bind("<Enter>", lambda e, i=i: self._al_entrar(i))
            b.bind("<Up>", lambda e: self._mover_foco(-1))
            b.bind("<Down>", lambda e: self._mover_foco(1))
            b.bind("<KeyPress-w>", lambda e: self._mover_foco(-1))
            b.bind("<KeyPress-W>", lambda e: self._mover_foco(-1))
            b.bind("<KeyPress-s>", lambda e: self._mover_foco(1))
            b.bind("<KeyPress-S>", lambda e: self._mover_foco(1))
            b.bind("<Tab>", lambda e: self._mover_foco(1))
            b.bind("<Shift-Tab>", lambda e: self._mover_foco(-1))
            b.bind("<Return>", self._aceptar_foco)
            b.bind("<Escape>", lambda e: self._tecla_escape())
            # Space: activación nativa del Button con foco (keyrelease).

    def _al_entrar(self, idx: int) -> None:
        # Sin "break": si se corta la cadena de bindings, el binding de
        # clase del Button no marca el estado *active* y el clic (y Space)
        # dejan de invocar el comando.
        self._fijar_foco(idx)

    def _fijar_foco(self, idx: int) -> str:
        botones = self._foco_botones
        if not botones:
            return "break"
        anterior = self._foco_activo
        self._foco_activo = idx % len(botones)
        V.pintar_activa(botones, self._foco_activo)
        if anterior != self._foco_activo:
            self._animar_foco(botones, anterior, self._foco_activo)
        botones[self._foco_activo].focus_force()
        return "break"

    def _mover_foco(self, direccion: int) -> str:
        anterior = self._foco_activo
        resultado = self._fijar_foco(anterior + direccion)
        if anterior != self._foco_activo:
            self.tocar_sonido("navegar")
        return resultado

    def _aceptar_foco(self, evento=None) -> str:
        if self._foco_botones:
            self.tocar_sonido("confirmar")
            self._foco_botones[self._foco_activo].invoke()
        return "break"

    def _tecla_escape(self) -> str:
        if self._modal is not None:
            self._cerrar_modal()
        elif self.vista == "portada":
            self._abrir_modal("salir")
        return "break"

    def _animar_foco(self, botones, anterior: int, nuevo: int) -> None:
        """Transición de fondo del foco en 100 ms (4×25), solo con animaciones."""
        if not self.prog.anim or anterior == nuevo:
            return
        if not (0 <= anterior < len(botones) and 0 <= nuevo < len(botones)):
            return
        b_old, b_new = botones[anterior], botones[nuevo]
        if (getattr(b_old, "_principal", False) or getattr(b_new, "_principal", False)
                or getattr(b_old, "_danger", False) or getattr(b_new, "_danger", False)):
            return
        if self._transicion_job:
            try:
                self.after_cancel(self._transicion_job)
            except tk.TclError:
                pass

        def _mezclar(hex1: str, hex2: str, t: float) -> str:
            c1 = tuple(int(hex1[i:i + 2], 16) for i in (1, 3, 5))
            c2 = tuple(int(hex2[i:i + 2], 16) for i in (1, 3, 5))
            return "#%02x%02x%02x" % tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))

        def paso(k: int) -> None:
            if not b_old.winfo_exists() or not b_new.winfo_exists():
                return
            t = k / 4
            b_old.config(bg=_mezclar(T.BG_HOVER, T.PANEL_ELEVADO, t))
            b_new.config(bg=_mezclar(T.PANEL_ELEVADO, T.BG_HOVER, t))
            if k < 4:
                self._transicion_job = self.after(25, paso, k + 1)
            else:
                V.pintar_activa(botones, self._foco_activo)

        self._transicion_job = self.after(25, paso, 1)

    # Compatibilidad con tests/llamadores previos de la portada.
    def _mover_foco_portada(self, direccion: int) -> str:
        return self._mover_foco(direccion)

    def _aceptar_portada(self, evento=None) -> str:
        return self._aceptar_foco(evento)

    def tocar_sonido(self, nombre: str = "ui") -> None:
        """Gancho único de audio de UI; conserva `prog.sonido` como preferencia."""
        if not getattr(self, "prog", None) or not self.prog.sonido:
            return
        try:
            self.reproductor_sonido.reproducir(nombre)
        except Exception:
            # Fallos de PulseAudio/ALSA/dispositivo nunca tumban la GUI.
            pass

    def _guardar_prog(self) -> None:
        self.servicio.repo.guardar(self.prog)

    def _toggle_sonido(self) -> bool:
        activar = not self.prog.sonido
        self.prog.sonido = activar
        self._guardar_prog()
        if activar:
            self.tocar_sonido("toggle")
        return activar

    def _toggle_anim(self) -> bool:
        self.prog.anim = not self.prog.anim
        self._guardar_prog()
        return self.prog.anim

    def _toggle_completa(self) -> bool:
        self.prog.pantalla_completa = not self.prog.pantalla_completa
        try:
            self.attributes("-fullscreen", self.prog.pantalla_completa)
        except tk.TclError:
            pass
        self._guardar_prog()
        return self.prog.pantalla_completa

    def _cambiar_escala(self, delta: float) -> float:
        self.prog.ui_scale = T.fijar_escala(self.prog.ui_scale + delta)
        self._guardar_prog()
        self._escala_cambiada = True
        return self.prog.ui_scale

    def _abrir_modal(self, tipo: str, con_admin: bool = False) -> None:
        if self._modal is not None:
            return
        self._activa_previa = self._foco_activo
        self._foco_previa_lista = list(self._foco_botones)
        # Reemplazo de view (sin superponer feo): se oculta el panel de la
        # portada y el pie; el overlay ocupa el centro sobre el fondo.
        if self.vista == "portada" and self.portada.winfo_children():
            panel = self.portada.winfo_children()[0]
            self._panel_place = panel.place_info()
            panel.place_forget()
            self._panel_oculto = panel
            self.portada.itemconfig("pie", state="hidden")
        paginas = None
        if tipo == "salir":
            win, botones = V.vista_modal_salir(
                self, on_confirmar=self.destroy, on_cancelar=self._cerrar_modal)
        else:
            win, botones, paginas = V.vista_modal_opciones(
                self, self.prog, on_sonido=self._toggle_sonido,
                on_escala=self._cambiar_escala, on_completa=self._toggle_completa,
                on_anim=self._toggle_anim, on_cerrar=self._cerrar_modal,
                con_admin=con_admin, pagina_inicial=1 if con_admin else 0,
                on_reset_arena=self._reset_arena_trabajo,
                on_reset_progreso=self._modal_reset_progreso,
                rutas=self.servicio.lab.rutas(),
                on_cambiar_pagina=self._al_cambiar_pagina_opciones)
        self._modal = win
        self._modal_paginas = paginas
        self._foco_botones = botones
        todos: list[tk.Button] = []
        for b in [*botones, *[x for pg in (paginas or []) for x in pg]]:
            if b not in todos:
                todos.append(b)
        self._enlazar_foco(todos)
        win.grab_set()
        self._foco_activo = 0
        # SALIR: foco en CANCELAR. OPCIONES: primer control (tras las pestañas).
        self._fijar_foco(2 if con_admin else 0)

    def _al_cambiar_pagina_opciones(self, _idx: int, botones_pagina) -> None:
        self._foco_botones = botones_pagina
        con_tabs = bool(self._modal_paginas and len(self._modal_paginas) > 1)
        self._fijar_foco(2 if con_tabs else 0)

    def _cerrar_modal(self) -> str:
        if self._modal is None:
            return "break"
        win = self._modal
        self._modal = None
        try:
            win.grab_release()
        except tk.TclError:
            pass
        win.destroy()
        if self._panel_oculto is not None:
            if self._panel_oculto.winfo_exists() and self._panel_place:
                self._panel_oculto.place(**self._panel_place)
            self.portada.itemconfig("pie", state="normal")
            self._panel_oculto = None
            self._panel_place = None
        self._modal_paginas = None
        if self._escala_cambiada:
            self._escala_cambiada = False
            if self.vista == "portada":
                self.mostrar_portada()
            else:
                self.mostrar_actual()
            return "break"
        self._foco_botones = self._foco_previa_lista or self._botones_portada
        if self.vista == "portada" and self._foco_botones:
            self._fijar_foco(self._activa_previa)
        return "break"

    def _entrar(self):
        self.portada.pack_forget()
        self.lab.pack(fill="both", expand=True)


def lanzar():
    """Punto de entrada gráfico Tk (importa tkinter solo aquí)."""
    app = LaboratorioGUI()
    app.mainloop()
