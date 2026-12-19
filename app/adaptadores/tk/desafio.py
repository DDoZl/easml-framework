"""Diálogo de desafío (quiz) en Tk: `Toplevel` modal sobre ControladorQuiz.

La lógica vive en `app.dominio.quiz`; esto es solo presentación.
"""

import tkinter as tk
from tkinter import ttk

from app.adaptadores.tk import theme as T
from app.adaptadores.tk.views import boton, etiqueta, limpiar
from app.dominio.quiz import CONFIG_DIFICULTADES, ControladorQuiz

DEMORA_AVANCE_MS = 2000


def construir_dialogo(root: tk.Tk, modulo_key: str,
                      dificultad_fija: str | None = None,
                      on_finalizar=None) -> tk.Toplevel:
    """Crea el diálogo de desafío (modal). on_finalizar(slug, datos) al terminar."""
    ctrl = ControladorQuiz(modulo_key)
    win = tk.Toplevel(root)
    win.title(f"Desafío — {modulo_key}")
    win.geometry("620x520")
    win.config(bg=T.BG)
    win.transient(root)
    win.grab_set()

    etiqueta(win, f"DESAFÍO: {modulo_key}", fg=T.ACCENT, bold=True, size=16,
             bg=T.BG).pack(fill="x", padx=14, pady=(12, 4))
    info = etiqueta(win, "", fg=T.TEXTO_DIM, size=11, bg=T.BG)
    info.pack(fill="x", padx=14)
    area = tk.Frame(win, bg=T.BG)
    area.pack(fill="both", expand=True, padx=14, pady=8)
    resultado = etiqueta(win, "", fg=T.VERDE, bg=T.BG, wraplength=580)
    resultado.pack(fill="x", padx=14)
    barra = ttk.Progressbar(win, maximum=100, value=0)
    barra.pack(fill="x", padx=14, pady=(6, 12))
    dificultad = {"valor": dificultad_fija or "facil"}

    def refrescar_barra():
        barra["value"] = (ctrl.indice / len(ctrl.desafios) * 100) if ctrl.desafios else 0

    def cerrar():
        win.grab_release()
        win.destroy()

    def mostrar_selector():
        limpiar(area)
        resultado.config(text="Selecciona la dificultad:", fg=T.TEXTO)
        var = tk.StringVar(master=win, value=dificultad["valor"])
        for clave, cfg in CONFIG_DIFICULTADES.items():
            fila = tk.Frame(area, bg=T.BG_CARD, padx=10, pady=8)
            fila.pack(fill="x", pady=3)
            tk.Radiobutton(fila, text=f"{cfg['nombre']}  —  {cfg['descripcion']}",
                           variable=var, value=clave, font=T.fuente(12),
                           fg=T.TEXTO, bg=T.BG_CARD, selectcolor=T.BG_PANEL,
                           activebackground=T.BG_CARD,
                           command=lambda c=clave: dificultad.update(valor=c),
                           ).pack(side="left", anchor="w")
        boton(area, "Comenzar", iniciar, fg=T.TEXTO_SOBRE_NEON, bg=T.ACCENT, side="top")
        refrescar_barra()

    def iniciar():
        ctrl.iniciar(dificultad["valor"])
        mostrar_pregunta()

    def mostrar_pregunta():
        d = ctrl.pregunta_actual()
        if d is None:
            mostrar_final()
            return
        cfg = ctrl.motor.obtener_config()
        info.config(text=f"Dificultad: {cfg['nombre']}  |  "
                         f"Pregunta {ctrl.indice + 1}/{len(ctrl.desafios)}")
        resultado.config(text="")
        limpiar(area)
        card = tk.Frame(area, bg=T.BG_CARD, padx=12, pady=10)
        card.pack(fill="x", pady=4)
        etiqueta(card, d.pregunta, fg=T.TEXTO, bold=True, bg=T.BG_CARD,
                 wraplength=560).pack(fill="x")
        for i, opcion in enumerate(d.opciones):
            boton(area, f"{i + 1}. {opcion}", (lambda idx=i: responder(idx)),
                  side="top")
            area.winfo_children()[-1].pack(fill="x", pady=2)
        if ctrl.pistas_restantes() <= 0:
            etiqueta(area, "[PISTA] Agotada", fg=T.TEXTO_DIM, size=11,
                     bg=T.BG).pack(anchor="w", pady=4)
        else:
            boton(area, f"[PISTA] Pedir pista ({ctrl.pistas_restantes()} restantes)",
                  pedir_pista, fg=T.AMARILLO, side="left")
        refrescar_barra()

    def responder(idx: int):
        res = ctrl.responder(idx)
        if res is None:
            return
        correcto, mensaje = res
        if correcto:
            resultado.config(text=f"[OK] Correcto!  {mensaje}", fg=T.VERDE)
        else:
            resultado.config(text=f"[--] {mensaje}", fg=T.ROJO)
        for w in area.winfo_children():
            for sub in w.winfo_children() if hasattr(w, "winfo_children") else []:
                if isinstance(sub, tk.Button):
                    sub.config(state="disabled")
            if isinstance(w, tk.Button):
                w.config(state="disabled")
        win.after(DEMORA_AVANCE_MS, _avanzar)

    def _avanzar():
        if ctrl.avanzar():
            mostrar_pregunta()
        else:
            mostrar_final()

    def pedir_pista():
        pista = ctrl.pedir_pista()
        if pista is None:
            return
        resultado.config(text=f"[PISTA] {pista}", fg=T.AMARILLO)
        mostrar_pregunta_sin_reset()

    def mostrar_pregunta_sin_reset():
        # Re-pinta solo el botón de pista (índice/estado se conservan).
        cfg_txt = (f"[PISTA] Agotada" if ctrl.pistas_restantes() <= 0
                   else f"[PISTA] Pedir pista ({ctrl.pistas_restantes()} restantes)")
        for w in area.winfo_children():
            if isinstance(w, tk.Button) and w.cget("text").startswith("[PISTA]"):
                w.config(text=cfg_txt,
                         state="disabled" if ctrl.pistas_restantes() <= 0 else "normal")
                return
        mostrar_pregunta()

    def mostrar_final():
        datos = ctrl.finalizar()
        if on_finalizar is not None:
            on_finalizar(modulo_key, datos)
        estado = "[OK] APROBADO" if datos["aprobado"] else "[--] NO APROBADO"
        color_estado = T.VERDE if datos["aprobado"] else T.ROJO
        info.config(text="")
        resultado.config(text="")
        limpiar(area)
        card = tk.Frame(area, bg=T.BG_CARD, padx=14, pady=12)
        card.pack(fill="x", pady=6)
        etiqueta(card, "RESULTADO", fg=T.ACCENT, bold=True, bg=T.BG_CARD).pack(anchor="w")
        for lbl, val, col in [
            ("Correctas", f"{datos['correctas']}/{datos['total']}", T.TEXTO),
            ("Puntos", str(datos["puntos"]), T.TEXTO),
            ("Tiempo", f"{datos['tiempo']:.1f}s", T.TEXTO),
            ("Estado", estado, color_estado),
        ]:
            fila = tk.Frame(card, bg=T.BG_CARD)
            fila.pack(fill="x", pady=2)
            etiqueta(fila, lbl, fg=T.TEXTO_DIM, bg=T.BG_CARD).pack(side="left")
            etiqueta(fila, val, fg=col, bold=(lbl == "Estado"), bg=T.BG_CARD).pack(side="left", padx=8)
        boton(win, "Cerrar", cerrar, fg=T.TEXTO_SOBRE_NEON, bg=T.ACCENT, side="bottom")
        barra["value"] = 100

    if not ctrl.desafios:
        etiqueta(area, "Este módulo no tiene desafíos disponibles.",
                 fg=T.TEXTO_DIM, bg=T.BG).pack(anchor="w")
        boton(win, "Cerrar", cerrar, side="bottom")
    elif dificultad_fija is not None:
        dificultad["valor"] = dificultad_fija
        iniciar()
    else:
        mostrar_selector()
    return win
