"""GUI Tkinter (app/adaptadores/tk) + entrypoint `python -m app`.

La lógica (ejecutor, tema, quiz puro) corre sin display. Los tests de
widgets se omiten si no hay DISPLAY/Tk (en CI Linux se corren con xvfb-run).
Ningún test abre una ventana interactiva: se construye y se destruye.
"""

import os
import subprocess
import sys
import tempfile
import unittest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _hay_display() -> bool:
    try:
        import tkinter as tk
        raiz = tk.Tk()
        raiz.destroy()
        return True
    except Exception:  # noqa: BLE001 - cualquier fallo = sin display usable
        return False


HAY_DISPLAY = _hay_display()


class TestEntryPoint(unittest.TestCase):
    """`python -m app --help/--clean` no requieren Tk ni abren ventana."""

    def _run(self, *args, timeout=60):
        return subprocess.run(
            [sys.executable, "-m", "app", *args],
            capture_output=True, text=True, timeout=timeout, cwd=_REPO_ROOT,
        )

    def test_help(self):
        result = self._run("--help")
        self.assertEqual(result.returncode, 0, f"stderr:\n{result.stderr}")
        self.assertIn("python -m app", result.stdout)

    def test_clean(self):
        result = self._run("--clean")
        self.assertEqual(result.returncode, 0, f"stderr:\n{result.stderr}")


class TestEjecutor(unittest.TestCase):
    """app.adaptadores.proceso: eventos serializables, sin Tk."""

    def test_lineas_limpias(self):
        from app.adaptadores.proceso import lineas_limpias
        self.assertEqual(
            lineas_limpias("\x1b[32m hola \x1b[0m\n\n  mundo\n"),
            ["hola", "mundo"],
        )

    def _script_temp(self, cuerpo: str) -> str:
        fd, ruta = tempfile.mkstemp(suffix=".py")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(cuerpo)
        self.addCleanup(lambda: os.path.exists(ruta) and os.remove(ruta))
        return ruta

    def test_ejecutar_emite_eventos(self):
        from app.adaptadores.proceso import EjecutorProcesos
        ruta = self._script_temp("print('hola frozen')\n")
        eventos = []
        EjecutorProcesos().ejecutar(ruta, "test", eventos.append)
        self.assertEqual(eventos[0].tipo, "linea")
        self.assertEqual(eventos[0].texto, "hola frozen")
        self.assertEqual(eventos[-1].tipo, "fin")
        self.assertEqual(eventos[-1].codigo, 0)

    def test_ejecutar_sync_acepta_callback_sync(self):
        from app.adaptadores.proceso import EjecutorProcesos
        ruta = self._script_temp("print('ok')\n")
        self.assertTrue(EjecutorProcesos().ejecutar_sync(ruta))

    def test_frozen_exit_ok_y_codigo(self):
        import app.adaptadores.proceso as P
        original = P._es_congelado
        self.addCleanup(setattr, P, "_es_congelado", original)
        P._es_congelado = lambda: True  # type: ignore[misc]
        ok = self._script_temp("import sys\nprint('hola frozen')\n")
        eventos: list = []
        P.EjecutorProcesos().ejecutar(ok, "test", eventos.append)
        self.assertIn("hola frozen", [e.texto for e in eventos])
        self.assertEqual(eventos[-1].codigo, 0)
        mal = self._script_temp("import sys; sys.exit(3)\n")
        eventos = []
        P.EjecutorProcesos().ejecutar(mal, "test", eventos.append)
        self.assertEqual(eventos[-1].codigo, 1)

    def test_frozen_excepcion_no_mata(self):
        import app.adaptadores.proceso as P
        original = P._es_congelado
        self.addCleanup(setattr, P, "_es_congelado", original)
        P._es_congelado = lambda: True  # type: ignore[misc]
        ruta = self._script_temp("raise RuntimeError('boom')\n")
        self.assertFalse(P.EjecutorProcesos().ejecutar_sync(ruta))


class TestTema(unittest.TestCase):
    def test_constantes_y_paleta(self):
        from app.adaptadores.tk import theme as T
        self.assertEqual(T.BG, "#0D0F14")
        self.assertEqual(T.BG_CONSOLA, "#0A0C10")
        self.assertEqual(set(T.COLOR_CIA),
                         {"Confidencialidad", "Integridad", "Disponibilidad"})
        self.assertTrue(T.icono_modulo("trojan").endswith("trojan.png"))
        self.assertTrue(T.icono_cia("Integridad").endswith("integridad.png"))

    def test_escala_ui_clamp_y_fuente(self):
        from app.adaptadores.tk import theme as T

        try:
            self.assertEqual(T.fijar_escala(9.0), 1.35)
            self.assertEqual(T.fuente(10), (T.FUENTE, 14))
            self.assertEqual(T.fijar_escala(0.1), 0.85)
            self.assertEqual(T.escalar(100), 85)
            self.assertEqual(T.fijar_escala("basura"), 1.0)
        finally:
            T.fijar_escala(1.0)


class TestQuizPuro(unittest.TestCase):
    def test_flujo_completo(self):
        from app.dominio.quiz import ControladorQuiz
        ctrl = ControladorQuiz("trojan")
        self.assertTrue(ctrl.desafios)
        ctrl.iniciar("facil")
        d = ctrl.pregunta_actual()
        correcto, _mensaje = ctrl.responder(d.respuesta_correcta)
        self.assertTrue(correcto)
        self.assertFalse(ctrl.avanzar())  # trojan tiene 1 desafío
        datos = ctrl.finalizar()
        self.assertEqual(datos["correctas"], 1)
        self.assertTrue(datos["aprobado"])

    def test_modulo_sin_desafios(self):
        from app.dominio.quiz import ControladorQuiz
        ctrl = ControladorQuiz("no_existe")
        self.assertEqual(ctrl.desafios, [])
        self.assertIsNone(ctrl.pregunta_actual())


def _recorrer(widget):
    yield widget
    for hijo in widget.winfo_children():
        yield from _recorrer(hijo)


@unittest.skipUnless(HAY_DISPLAY, "sin display Tk usable (xvfb-run en CI Linux)")
class TestWidgetsTk(unittest.TestCase):
    def test_construir_app_y_navegar(self):
        from app.adaptadores.tk.main import LaboratorioGUI
        app = LaboratorioGUI()
        try:
            app._entrar()
            app.mostrar_tutorial()
            app.mostrar_dashboard()
            app.mostrar_modulo(app.idx_por_slug["trojan"])
            textos = [w.cget("text") for w in _recorrer(app)
                      if w.winfo_class() == "Button"]
            self.assertTrue(any("ZEUS" in str(t) for t in textos))
            # Guía nativa: índice de secciones + Text
            app.acc_guia()
            self.assertTrue(any(w.winfo_class() == "Listbox" for w in _recorrer(app)))
            # Sin scrollbars clásicas: todo es CyberScrollbar (Canvas).
            import tkinter as tk

            from app.adaptadores.tk.scrollbar import CyberScrollbar

            widgets = list(_recorrer(app))
            self.assertFalse(any(isinstance(w, tk.Scrollbar) for w in widgets))
            self.assertGreaterEqual(
                sum(isinstance(w, CyberScrollbar) for w in widgets), 4)
        finally:
            app.destroy()

    def test_portada_canvas_con_fondo(self):
        from app.adaptadores.tk.fondo import EasmlBgCanvas
        from app.adaptadores.tk.main import LaboratorioGUI

        app = LaboratorioGUI()
        try:
            self.assertIsInstance(app.portada, EasmlBgCanvas)
            app.geometry("1000x700")
            app.update_idletasks()
            ancho, alto = app.portada.winfo_width(), app.portada.winfo_height()
            if ancho > 1 and alto > 1:
                app.portada._redibujar((ancho, alto))
            self.assertIsNotNone(app.portada._foto)
            textos = [str(w.cget("text")) for w in _recorrer(app)
                      if w.winfo_class() in ("Label", "Button")]
            self.assertIn("EASML", textos)
            self.assertTrue(any(t.startswith("JUGAR: ZEUS") for t in textos))
            self.assertIn("CÓMO JUGAR", textos)
            # Simetría: los cuatro botones comparten ancho y alto exactos.
            app.update_idletasks()
            anchos = {b.winfo_width() for b in app._botones_portada}
            altos = {b.winfo_height() for b in app._botones_portada}
            self.assertEqual(len(anchos), 1, anchos)
            self.assertEqual(len(altos), 1, altos)
            # Pie a 960px: versión corta y hints dentro del Canvas, sin corte.
            app.portada._redibujar((960, 600))
            app.update_idletasks()
            bbox_pie = app.portada.bbox("pie")
            self.assertIsNotNone(bbox_pie)
            self.assertGreaterEqual(bbox_pie[0], 0)
            self.assertLessEqual(bbox_pie[2], 960)
            izq = app.portada._items_pie[0][0]
            self.assertEqual(app.portada.itemcget(izq, "text"), "v1.0.1B")
            app.portada._redibujar((ancho, alto))
            self.assertIn("OPCIONES", textos)
            self.assertIn("SALIR", textos)
            # Navegación por teclado: ↓ avanza cíclicamente entre botones.
            app._botones_portada[0].focus_force()
            app.update()
            self.assertEqual(app._mover_foco_portada(1), "break")
            # La fuente de verdad es activeIndex (focus_get depende del WM).
            self.assertEqual(app._foco_activo, 1)
        finally:
            app.destroy()

    def test_portada_hover_teclas_y_modales(self):
        import tkinter as tk

        from app.adaptadores.tk import theme as T
        from app.adaptadores.tk.main import LaboratorioGUI

        app = LaboratorioGUI()
        escala_orig = app.prog.ui_scale
        try:
            app.update()
            botones = app._botones_portada
            self.assertEqual(len(botones), 4)
            # Hover = foco: entrar al 3er botón mueve el índice activo.
            botones[2].event_generate("<Enter>")
            app.update()
            self.assertEqual(app._foco_activo, 2)
            # S avanza igual que ↓.
            botones[2].event_generate("<KeyPress-s>")
            app.update()
            self.assertEqual(app._foco_activo, 3)
            # Esc en portada abre la confirmación de salida (no destruye).
            botones[3].event_generate("<Escape>")
            app.update()
            self.assertIsNotNone(app._modal)
            app._cerrar_modal()
            app.update()
            self.assertIsNone(app._modal)
            # OPCIONES: la escala cambia el factor global y persiste.
            panel_portada = app.portada.winfo_children()[0]
            app._abrir_modal("opciones")
            app.update()
            self.assertIsNotNone(app._modal)
            # Reemplazo de view: el panel de portada queda oculto tras el modal.
            self.assertFalse(panel_portada.winfo_ismapped())
            # SPA: el modal es un overlay dentro de la ventana, no un Toplevel.
            self.assertIsInstance(app._modal, tk.Frame)
            self.assertNotIsInstance(app._modal, tk.Toplevel)
            self.assertGreater(app._cambiar_escala(0.05), escala_orig)
            self.assertEqual(T.escala_ui(), app.prog.ui_scale)
        finally:
            # Restaurar la escala real del usuario (este test usa su repo).
            app.prog.ui_scale = escala_orig
            T.fijar_escala(escala_orig)
            try:
                app._guardar_prog()
                app._cerrar_modal()
            except tk.TclError:
                pass
            app.destroy()

    def test_portada_clic_redirige(self):
        # Regresión: el binding <Enter> no debe cortar la cadena (botón sin
        # estado *active* = clic que no invoca). Clic real simulado.
        from app.adaptadores.tk.main import LaboratorioGUI

        def _clic(app, b):
            app.update_idletasks()
            app.update()
            b.event_generate("<Enter>")
            app.update()
            x, y = b.winfo_width() // 2, b.winfo_height() // 2
            b.event_generate("<ButtonPress-1>", x=x, y=y)
            b.event_generate("<ButtonRelease-1>", x=x, y=y)
            app.update()

        app = LaboratorioGUI()
        try:
            app.update()
            _clic(app, app._botones_portada[2])  # OPCIONES abre su modal
            self.assertIsNotNone(app._modal)
            app._cerrar_modal()
            app.update()
            _clic(app, app._botones_portada[0])  # JUGAR entra a ZEUS (trojan)
            self.assertEqual(app.vista, "modulo")
            self.assertEqual(app.modulo_idx, app.idx_por_slug["trojan"])
        finally:
            app.destroy()

    def test_cyber_scrollbar_set_drag_rueda(self):
        import tkinter as tk

        from app.adaptadores.tk.main import LaboratorioGUI
        from app.adaptadores.tk.scrollbar import CyberScrollbar

        app = LaboratorioGUI()
        try:
            llamadas = []
            sb = CyberScrollbar(app, comando=lambda *a: llamadas.append(a))
            sb.place(x=10, y=10, width=14, height=200)
            objetivo = tk.Frame(app)
            objetivo.place(x=40, y=10, width=100, height=100)
            sb.vincular_objetivo(objetivo)
            app.update_idletasks()
            app.update()

            # set(): thumb proporcional; visible completo -> oculto.
            sb.set(0.0, 0.5)
            app.update_idletasks()
            top, largo, _ = sb._geometria()
            bbox = sb.bbox("thumb")
            self.assertAlmostEqual(bbox[1], top, delta=1)
            self.assertAlmostEqual(bbox[3] - bbox[1], largo, delta=1)
            self.assertEqual(sb.itemcget(sb._thumb, "state"), "normal")
            sb.set(0.0, 1.0)
            self.assertEqual(sb.itemcget(sb._thumb, "state"), "hidden")

            # Arrastre con offset: sin salto al tomar el thumb.
            sb.set(0.0, 0.5)
            app.update_idletasks()
            top, _, max_top = sb._geometria()
            sb.event_generate("<ButtonPress-1>", x=7, y=int(top + 10))
            sb.event_generate("<B1-Motion>", x=7, y=int(top + 20))
            app.update()
            self.assertEqual(llamadas[-1][0], "moveto")
            self.assertAlmostEqual(llamadas[-1][1], 10 / max_top * 0.5, places=2)
            sb.event_generate("<ButtonRelease-1>", x=7, y=int(top + 20))
            app.update()

            # Clic en el riel: mueve proporcional hasta el límite.
            llamadas.clear()
            sb.event_generate("<ButtonPress-1>", x=7, y=195)
            app.update()
            self.assertGreaterEqual(llamadas[-1][1], 0.49)
            sb.event_generate("<ButtonRelease-1>", x=7, y=195)
            app.update()

            # Rueda X11 sobre el objetivo: ±0.1 de fracción.
            sb.set(0.2, 0.7)
            llamadas.clear()
            objetivo.event_generate("<Button-5>")
            app.update()
            self.assertEqual(llamadas[-1][0], "moveto")
            self.assertAlmostEqual(llamadas[-1][1], 0.3, places=6)

            # Al destruir el scrollbar, la rueda del objetivo queda des-enlazada.
            sb.destroy()
            llamadas.clear()
            objetivo.event_generate("<Button-5>")
            app.update()
            self.assertEqual(llamadas, [])
        finally:
            app.destroy()

    def test_fase_drawer_y_sidebar(self):
        from app.adaptadores.tk.main import LaboratorioGUI

        app = LaboratorioGUI()
        escenas_orig = list(app.prog.escenas.get("trojan", []))
        try:
            app.update()
            app._entrar()
            app.mostrar_modulo(app.idx_por_slug["trojan"])
            app.prog.escenas["trojan"] = []
            app._pintar_fase()
            self.assertEqual(app._btn_fase["setup"].cget("text"), "SETUP")
            self.assertIn("ACCIONES 0", app._lbl_estado_fase.cget("text"))
            app.prog.marcar_escena("trojan", "setup")
            app._pintar_fase()
            self.assertTrue(app._btn_fase["setup"].cget("text").startswith("✓"))
            # Simetría sin solapes incluso a 960px: fases en cuartos
            # iguales, acciones en tercios iguales, estado sin recorte.
            import time as _time

            app.geometry("960x600")
            anchos_fase = anchos_acc = []
            for _ in range(40):  # esperar a que el WM asiente el resize
                app.update()
                _time.sleep(0.05)
                anchos_fase = [app._btn_fase[n].winfo_width()
                               for n in ("setup", "simular", "defensa", "clean")]
                anchos_acc = [app._btn_fase[n].winfo_width()
                              for n in ("luchar", "juego", "guia")]
                if (max(anchos_fase) - min(anchos_fase) <= 1
                        and max(anchos_acc) - min(anchos_acc) <= 1
                        and max(anchos_fase + anchos_acc)
                        - min(anchos_fase + anchos_acc) <= 1
                        and app._lbl_estado_fase.winfo_width()
                        == app._lbl_estado_fase.winfo_reqwidth()):
                    break
            self.assertLessEqual(max(anchos_fase) - min(anchos_fase), 1, anchos_fase)
            self.assertLessEqual(max(anchos_acc) - min(anchos_acc), 1, anchos_acc)
            anchos_todos = anchos_fase + anchos_acc
            self.assertLessEqual(max(anchos_todos) - min(anchos_todos), 1, anchos_todos)
            self.assertEqual(app._lbl_estado_fase.winfo_width(),
                             app._lbl_estado_fase.winfo_reqwidth())
            # Clean tardío (simular sin defensa) deja residuos y multa CIS.
            app.prog.escenas["trojan"] = ["simular"]
            lineas, multa = app._residuos_clean("trojan")
            self.assertGreater(multa, 0)
            self.assertTrue(any("IOCs" in l for l in lineas))
            app.prog.escenas["trojan"] = ["simular", "defensa"]
            self.assertEqual(app._residuos_clean("trojan")[1], 0)
            # Guía como drawer lateral: no reemplaza la vista del módulo.
            app.acc_guia()
            app.update()
            self.assertTrue(app._guia_abierta)
            self.assertEqual(app.vista, "modulo")
            self.assertTrue(app._drawer_guia.winfo_ismapped())
            self.assertGreaterEqual(app._drawer_guia.winfo_width(), 400)
            app.acc_guia()
            app.update()
            self.assertFalse(app._guia_abierta)
            # Sidebar acordeón: un solo mundo abierto, filas de ese mundo.
            otro = next(m for m in app.mundos if m != app._mundo_abierto)
            app._alternar_mundo(otro)
            app.update()
            self.assertEqual(set(app._filas_sidebar), set(app.mundos[otro]))
            texto_jefe = app._lbl_jefe_activo.cget("text")
            self.assertTrue(texto_jefe.startswith("JEFE ACTIVO · ")
                            or texto_jefe == "PANTEÓN COMPLETO", texto_jefe)
        finally:
            app.prog.escenas["trojan"] = escenas_orig
            app.destroy()

    def test_ajustes_modal_unico_sin_dlc(self):
        from app.adaptadores.tk.main import LaboratorioGUI

        app = LaboratorioGUI()
        try:
            app.update()
            app._entrar()
            app.mostrar_modulo(app.idx_por_slug["trojan"])
            app.update()
            # Sin DLC: un módulo no-core se ve con nombre real y habilitado.
            app._mundo_abierto = "Disponibilidad"
            app._construir_lista()
            app.update()
            fila = app._filas_sidebar["logic_bomb"]
            self.assertIn("CHERNOBYL", fila.cget("text"))
            self.assertEqual(fila.cget("state"), "normal")
            # OPCIONES (sidebar) abre el modal único (sin cambiar de vista),
            # aterrizando en la página Laboratorio.
            self.assertTrue(any(w.cget("text") == "OPCIONES"
                                for w in _recorrer(app._sidebar)
                                if w.winfo_class() == "Button"))
            app.mostrar_opciones()
            app.update()
            self.assertIsNotNone(app._modal)
            self.assertEqual(app.vista, "modulo")
            self.assertEqual(len(app._modal_paginas), 2)
            self.assertIs(app._foco_botones, app._modal_paginas[1])
            textos_modal = [str(w.cget("text")) for w in _recorrer(app._modal)
                            if w.winfo_class() in ("Button", "Label")]
            self.assertIn("RESET ARENA", textos_modal)
            self.assertIn("PREFERENCIAS", textos_modal)
            self.assertFalse(any("DLC" in t for t in textos_modal), textos_modal)
            # Cambiar de página mueve el foco a los botones de esa página.
            app._modal_paginas[1][0].invoke()
            app.update()
            self.assertIs(app._foco_botones, app._modal_paginas[0])
            app._cerrar_modal()
            app.update()
            self.assertIsNone(app._modal)
            self.assertEqual(app.vista, "modulo")
        finally:
            app.destroy()

    def test_dialogo_quiz(self):
        from app.adaptadores.tk.desafio import construir_dialogo
        from app.adaptadores.tk.main import LaboratorioGUI
        app = LaboratorioGUI()
        try:
            win = construir_dialogo(app, "trojan", dificultad_fija="facil")
            self.assertTrue(win.winfo_exists())
            win.destroy()
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main()
