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
from app.adaptadores.tk import theme as T
from app.adaptadores.tk import views as V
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
        self.vista = "dashboard"
        self.modulo_idx: int | None = None
        self.mapa_mundo: str | None = None
        self.combate: Combate | None = None
        self.ejecutando = False
        self._viendo_guia = False
        self._pendiente_escena: tuple[str, str] | None = None
        self.prog = self.servicio.repo.cargar()
        self.mundos = self.catalogo.modulos_por_mundo()
        self.campana = self.catalogo.orden_campana()
        self.slug_por_idx = {i: m.slug for i, m in enumerate(self.catalogo.modulos)}
        self.idx_por_slug = {m.slug: i for i, m in enumerate(self.catalogo.modulos)}
        self._cola: queue.Queue = queue.Queue()
        self._fotos = _FotoCache()
        self._filas_sidebar: dict[str, tk.Button] = {}

        self._construir()
        self.mostrar_portada()
        self.after(50, self._drenar_cola)

    # ── Construcción ───────────────────────────────────────────────────
    def _construir(self):
        # Portada (a pantalla completa hasta entrar)
        self.portada = tk.Frame(self, bg=T.BG)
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
        self._lbl_nombre = tk.Label(header, text="PANEL", font=T.fuente(16, True),
                                    fg=T.ACCENT, bg=T.BG_PANEL, anchor="w")
        self._lbl_nombre.pack(side="left", expand=True, fill="x")
        self._lbl_cis = tk.Label(header, text="", font=T.fuente(12),
                                 fg=T.TEXTO_DIM, bg=T.BG_PANEL, anchor="e")
        self._lbl_cis.pack(side="left")

        # Contenido con scroll vertical propio
        contenido_wrap = tk.Frame(derecha, bg=T.BG)
        contenido_wrap.pack(fill="both", expand=True, padx=8, pady=4)
        scroll_c = tk.Scrollbar(contenido_wrap, orient="vertical")
        scroll_c.pack(side="right", fill="y")
        self._canvas = tk.Canvas(contenido_wrap, bg=T.BG, highlightthickness=0,
                                 yscrollcommand=scroll_c.set)
        self._canvas.pack(side="left", fill="both", expand=True)
        scroll_c.config(command=self._canvas.yview)
        self.contenido = tk.Frame(self._canvas, bg=T.BG)
        self._canvas.create_window((0, 0), window=self.contenido, anchor="nw")
        self.contenido.bind("<Configure>",
                            lambda e: self._canvas.configure(
                                scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>",
                          lambda e: self._canvas.itemconfig(
                              1, width=e.width))

        botonera = tk.Frame(derecha, bg=T.BG)
        botonera.pack(fill="x", padx=8, pady=2)
        for texto, color, handler in [
            ("Setup", T.AMARILLO, self.acc_setup),
            ("Simular", T.ROJO, self.acc_simular),
            ("Defensa", T.AZUL, self.acc_defensa),
            ("Luchar", T.CYAN, self.acc_luchar),
            ("Clean", T.VERDE, self.acc_clean),
            ("Guía", T.MORADO, self.acc_guia),
            ("Juego", T.NARANJA, self.acc_juego),
        ]:
            tk.Button(botonera, text=texto, font=T.fuente(12), fg=color,
                      bg=T.BG_PANEL, activebackground=T.BG_HOVER,
                      relief="flat", cursor="hand2",
                      command=handler).pack(side="left", padx=3, pady=3)

        consola_cab = tk.Frame(derecha, bg=T.BG)
        consola_cab.pack(fill="x", padx=8)
        tk.Label(consola_cab, text="CONSOLA", fg=T.TEXTO_DIM,
                 font=T.fuente(11), bg=T.BG, anchor="w").pack(side="left", expand=True, fill="x")
        tk.Button(consola_cab, text="X", font=T.fuente(11), fg=T.TEXTO_DIM,
                  bg=T.BG_PANEL, relief="flat", command=self._limpiar_consola,
                  ).pack(side="right")
        caja = tk.Frame(derecha, bg=T.BG_CONSOLA)
        caja.pack(fill="x", padx=8, pady=(2, 8))
        scroll_log = tk.Scrollbar(caja, orient="vertical")
        scroll_log.pack(side="right", fill="y")
        self.consola = tk.Text(caja, height=8, bg=T.BG_CONSOLA, fg=T.TEXTO_CONSOLA,
                               font=T.fuente(11), insertbackground=T.TEXTO,
                               selectbackground=T.BG_HOVER, padx=6, pady=4,
                               state="normal", yscrollcommand=scroll_log.set)
        self.consola.pack(side="left", fill="both", expand=True)
        self.consola.tag_config("error", foreground=T.ROJO)
        self.consola.config(state="disabled")
        scroll_log.config(command=self.consola.yview)

    def _marco_scroll(self, parent) -> tk.Frame:
        """Frame interior con scroll vertical (canasta reutilizable)."""
        scroll = tk.Scrollbar(parent, orient="vertical")
        scroll.pack(side="right", fill="y")
        canvas = tk.Canvas(parent, bg=parent.cget("bg"), highlightthickness=0,
                           yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.config(command=canvas.yview)
        inner = tk.Frame(canvas, bg=parent.cget("bg"))
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>",
                   lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))
        return inner

    def _construir_sidebar(self):
        def btn(texto, color, handler):
            return tk.Button(self._sidebar, text=texto, font=T.fuente(12),
                             fg=color, bg=T.BG_PANEL, activebackground=T.BG_HOVER,
                             relief="flat", anchor="w", padx=10, pady=5,
                             cursor="hand2", command=handler)

        btn("PANEL", T.CYAN, self.mostrar_dashboard).pack(fill="x", padx=8, pady=(8, 2))
        btn("JUGAR", T.VERDE, self._ir_siguiente).pack(fill="x", padx=8, pady=2)
        tk.Label(self._sidebar, text="HISTORIAS", fg=T.TEXTO_DIM,
                 font=T.fuente(11), bg=T.BG_PANEL, anchor="w",
                 ).pack(fill="x", padx=10, pady=(8, 2))
        contenedor = tk.Frame(self._sidebar, bg=T.BG_PANEL)
        contenedor.pack(fill="both", expand=True, padx=4)
        self._lista_inner = self._marco_scroll(contenedor)
        self._lista_inner.config(bg=T.BG_PANEL)
        btn("JEFES", T.ROJO, self.mostrar_jefes).pack(fill="x", padx=8, pady=2)
        btn("AJUSTES", T.AMARILLO, self.mostrar_ajustes).pack(fill="x", padx=8, pady=2)
        btn("CÓMO JUGAR", T.MORADO, self.mostrar_tutorial).pack(fill="x", padx=8, pady=2)
        btn("MENÚ", T.TEXTO_DIM, self.mostrar_portada).pack(fill="x", padx=8, pady=(2, 8))
        self._construir_lista()

    def _construir_lista(self):
        V.limpiar(self._lista_inner)
        self._filas_sidebar.clear()
        dlc = self.prog.dlc
        for mundo, slugs in self.mundos.items():
            tk.Label(self._lista_inner, text=mundo.upper(), fg=T.TEXTO_DIM,
                     font=T.fuente(11), bg=T.BG_PANEL, anchor="w",
                     ).pack(fill="x", padx=8, pady=(8, 2))
            for slug in slugs:
                m = self.catalogo.por_slug(slug)
                idx = self.idx_por_slug[slug]
                bloqueado = not m.core and not dlc
                marca = "[DLC] " if bloqueado else ""
                img = self._fotos.obtener(T.icono_modulo(slug), 28)
                b = tk.Button(self._lista_inner,
                              text=f"{marca}{m.alias}\n{slug}",
                              font=T.fuente(12), justify="left", anchor="w",
                              fg=T.TEXTO_DIM if bloqueado else T.TEXTO,
                              bg=T.BG_HOVER if self.modulo_idx == idx else T.BG_PANEL,
                              activebackground=T.BG_HOVER, relief="flat",
                              padx=8, pady=4, cursor="hand2",
                              image=img, compound="left",
                              command=lambda i=idx: self.mostrar_modulo(i))
                if img is not None:
                    b.image = img  # type: ignore[attr-defined]
                if bloqueado:
                    b.config(state="disabled")
                b.pack(fill="x", padx=4, pady=1)
                self._filas_sidebar[slug] = b
        if self.modulo_idx is not None:
            slug_sel = self.slug_por_idx[self.modulo_idx]
            if slug_sel in self._filas_sidebar:
                self._filas_sidebar[slug_sel].config(bg=T.BG_HOVER)

    # ── Consola / cola de eventos ──────────────────────────────────────
    def _limpiar_consola(self):
        self.consola.config(state="normal")
        self.consola.delete("1.0", "end")
        self.consola.config(state="disabled")

    def log(self, linea: str):
        self.consola.config(state="normal")
        tag = "error" if linea.startswith(("[TIMEOUT]", "[ERROR]")) else None
        self.consola.insert("end", linea + "\n", tag)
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
                if self._pendiente_escena is not None:
                    slug, escena = self._pendiente_escena
                    self.prog.marcar_escena(slug, escena)
                    self.servicio.repo.guardar(self.prog)
            else:
                self.log(f"[ERROR] {ev.etiqueta} terminó con código {ev.codigo}")
            self._pendiente_escena = None
        self.ejecutando = False

    def _correr(self, script: str, etiqueta: str, inicio: str,
                escena: str | None = None):
        if self.ejecutando:
            return
        if not self.servicio.correr(script, etiqueta, self._on_evento_hilo):
            return
        self.ejecutando = True
        self._limpiar_consola()
        self.log(inicio)
        if escena is not None and self.modulo_idx is not None:
            self._pendiente_escena = (self.slug_por_idx[self.modulo_idx], escena)

    def _trabajo(self, fn, despues=None):
        """Corre `fn` en un hilo; `despues` (opcional) vuelve a la UI por cola."""
        def _hilo():
            fn()
            if despues is not None:
                self._encolar_tarea(despues)
        threading.Thread(target=_hilo, daemon=True).start()

    # ── Acciones de la botonera ────────────────────────────────────────
    def acc_setup(self):
        self._correr(self.servicio.ruta_setup(), "Setup",
                     "[SETUP] Preparando entorno de pruebas...", "setup")

    def acc_simular(self):
        if self.modulo_idx is None:
            return
        slug = self.slug_por_idx[self.modulo_idx]
        ruta, _def = self.servicio.rutas_scripts(slug)
        self._correr(ruta, f"{slug}/simulacion", f"[SIMULAR] Ejecutando {slug}...",
                     "simular")

    def acc_defensa(self):
        if self.modulo_idx is None:
            return
        slug = self.slug_por_idx[self.modulo_idx]
        _sim, ruta = self.servicio.rutas_scripts(slug)
        self._correr(ruta, f"{slug}/defensa",
                     f"[DEFENSA] Ejecutando mitigación para {slug}...", "defensa")

    def acc_clean(self):
        self._limpiar_consola()
        self.log("[CLEAN] Consola limpiada.")
        self.mostrar_actual()

    def acc_guia(self):
        if self.modulo_idx is None:
            return
        if self._viendo_guia:
            self._viendo_guia = False
            self.mostrar_actual()
            return
        md = self.servicio.leer_readme(self.slug_por_idx[self.modulo_idx])
        V.limpiar(self.contenido)
        if md is None:
            V.etiqueta(self.contenido, "Este módulo no tiene guía disponible.",
                       fg=T.TEXTO_DIM).pack(anchor="w")
        else:
            V.vista_guia(self.contenido, md)
        self._viendo_guia = True
        self._canvas.yview_moveto(0)

    def acc_juego(self):
        if self.modulo_idx is None:
            return
        slug = self.slug_por_idx[self.modulo_idx]
        if slug not in DESAFIOS_POR_MODULO:
            self.log(f"[JUEGO] {slug} no tiene desafíos disponibles.")
            return
        construir_dialogo(self, slug,
                          on_finalizar=lambda s, d: self._al_cerrar_quiz(s, d))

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

    def mostrar_dashboard(self):
        self.vista = "dashboard"
        self.modulo_idx = None
        self._construir_lista()
        self._header("MODO HISTORIA")
        siguiente = self.prog.siguiente_capitulo(self.campana)
        V.vista_menu(self.contenido, self.servicio, self.prog, siguiente,
                     on_jugar=lambda: self.mostrar_modulo(
                         self.idx_por_slug[self.prog.siguiente_capitulo(self.campana)]),
                     on_mapa=self.mostrar_mapa)
        self._canvas.yview_moveto(0)

    def mostrar_mapa(self, mundo: str):
        self.vista = "mapa"
        self.mapa_mundo = mundo
        self.modulo_idx = None
        self._construir_lista()
        self._header(f"MAPA: {mundo.upper()}")
        V.vista_mapa(self.contenido, self.servicio, self.prog, mundo,
                     on_capitulo=lambda s: self.mostrar_modulo(self.idx_por_slug[s]))
        self._canvas.yview_moveto(0)

    def mostrar_jefes(self):
        self.vista = "jefes"
        self.modulo_idx = None
        self._construir_lista()
        self._header("JEFES Y PANTEÓN")
        V.vista_jefes(self.contenido, self.servicio, self.prog,
                      on_rejugar=lambda s: self.mostrar_modulo(self.idx_por_slug[s]),
                      on_panteon=self._iniciar_panteon)
        self._canvas.yview_moveto(0)

    def mostrar_ajustes(self):
        self.vista = "ajustes"
        self.modulo_idx = None
        self._construir_lista()
        self._header("AJUSTES")

        def _dlc(valor: bool):
            self.prog.dlc = valor
            self.servicio.repo.guardar(self.prog)
            self.mostrar_ajustes()

        def _anim(valor: bool):
            self.prog.anim = valor
            self.servicio.repo.guardar(self.prog)

        def _reset_arena():
            def _trabajo():
                from app.adaptadores.proceso import EjecutorProcesos, lineas_limpias
                salida, _codigo = EjecutorProcesos().ejecutar_crudo(
                    self.servicio.ruta_setup(), ("--clean",))
                for linea in lineas_limpias(salida):
                    self._encolar_tarea(lambda l=linea: self.log(l))
            self._trabajo(_trabajo)

        def _reset_progreso():
            self.servicio.repo.reset()
            self.prog = self.servicio.repo.cargar()
            self.mostrar_ajustes()

        V.vista_ajustes(self.contenido, self.servicio, self.prog,
                        on_dlc=_dlc, on_anim=_anim, on_reset_arena=_reset_arena,
                        on_reset_progreso=_reset_progreso)
        self._canvas.yview_moveto(0)

    def mostrar_tutorial(self):
        self.vista = "tutorial"
        self.modulo_idx = None
        self._construir_lista()
        self._header("TUTORIAL")
        V.vista_tutorial(self.contenido)
        self._canvas.yview_moveto(0)

    def mostrar_modulo(self, idx: int):
        self.vista = "modulo"
        self._viendo_guia = False
        self.modulo_idx = idx
        slug = self.slug_por_idx[idx]
        m = self.catalogo.por_slug(slug)
        self._construir_lista()
        self._header(f"  {m.alias} ({slug})",
                     f"{m.cia} · {m.era} · {m.salon}", icono_cia=m.cia)
        V.vista_modulo(self.contenido, self.servicio, slug)
        self._canvas.yview_moveto(0)

    def mostrar_actual(self):
        if self.vista == "tutorial":
            self.mostrar_tutorial()
        elif self.vista == "modulo" and self.modulo_idx is not None:
            self.mostrar_modulo(self.modulo_idx)
        elif self.vista == "mapa" and self.mapa_mundo is not None:
            self.mostrar_mapa(self.mapa_mundo)
        elif self.vista == "jefes":
            self.mostrar_jefes()
        elif self.vista == "ajustes":
            self.mostrar_ajustes()
        elif self.vista == "combate" and self.combate is not None:
            self.mostrar_combate()
        else:
            self.mostrar_dashboard()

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
                        on_parchar=_parchar, on_capturar=_capturar)
        self._canvas.yview_moveto(0)

    # ── Portada ────────────────────────────────────────────────────────
    def mostrar_portada(self):
        self.vista = "portada"
        era_lab_visible = self.lab.winfo_ismapped()
        if era_lab_visible:
            self.lab.pack_forget()
        self.portada.pack(fill="both", expand=True)
        siguiente = self.prog.siguiente_capitulo(self.campana)
        V.vista_portada(self.portada, self.servicio, siguiente,
                        on_jugar=lambda: (self._entrar(),
                                          self.mostrar_modulo(self.idx_por_slug[
                                              self.prog.siguiente_capitulo(self.campana)])),
                        on_como=lambda: (self._entrar(), self.mostrar_tutorial()))

    def _entrar(self):
        self.portada.pack_forget()
        self.lab.pack(fill="both", expand=True)


def lanzar():
    """Punto de entrada gráfico Tk (importa tkinter solo aquí)."""
    app = LaboratorioGUI()
    app.mainloop()
