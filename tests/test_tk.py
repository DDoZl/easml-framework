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
            self.assertTrue(any("EISENHORSE" in str(t) for t in textos))
            # Guía nativa: índice de secciones + Text
            app.acc_guia()
            self.assertTrue(any(w.winfo_class() == "Listbox" for w in _recorrer(app)))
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
