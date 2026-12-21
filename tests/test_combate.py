"""Combate por turnos: daño verificado y captura (reglas puras + puerto disco)."""

import os
import random
import shutil
import unittest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class CombateTests(unittest.TestCase):
    def setUp(self):
        os.environ["EASML_HOME"] = os.path.join(_REPO_ROOT, ".tmp-combate")
        if os.path.isdir(os.environ["EASML_HOME"]):
            shutil.rmtree(os.environ["EASML_HOME"])
        os.makedirs(os.environ["EASML_HOME"], exist_ok=True)
        from modulos.common.paths import ensure_lab_data_dirs
        from core.lab_setup import deploy_sandbox
        import io
        from contextlib import redirect_stdout
        self.paths = ensure_lab_data_dirs()
        with redirect_stdout(io.StringIO()):
            deploy_sandbox(self.paths)

    def tearDown(self):
        shutil.rmtree(os.environ["EASML_HOME"], ignore_errors=True)
        os.environ.pop("EASML_HOME", None)

    def _combate(self, slug="trojan", rng=None):
        from app.adaptadores.disco import LabDisco
        from app.dominio.combate import Combate
        return Combate(slug, medir_sanos=LabDisco().medir_sanos, rng=rng)

    def _corromper(self, nombre="documento.txt"):
        with open(os.path.join(self.paths.lab_dir, nombre), "w") as f:
            f.write("CORRUPTO")

    def _restaurar(self, nombre="documento.txt"):
        shutil.copy2(os.path.join(self.paths.samples_dir, nombre),
                     os.path.join(self.paths.lab_dir, nombre))

    def test_hp_es_integridad_real(self):
        from app.adaptadores.disco import LabDisco
        self.assertEqual(LabDisco().medir_sanos(), (12, 12))
        c = self._combate()
        self.assertEqual(c.heroe_hp, 100)
        self._corromper()
        self.assertEqual(c.heroe_hp, 92)

    def test_atacar_solo_dana_si_restaura(self):
        self._corromper()
        c = self._combate()
        c.atacar(lambda: (self._restaurar(), True)[1])
        self.assertEqual(c.enemigo_hp, 75)
        c2 = self._combate()
        c2.atacar(lambda: False)
        self.assertEqual(c2.enemigo_hp, 95)

    def test_analizar_parchar_y_captura(self):
        c = self._combate()
        texto = c.analizar()
        self.assertIn("Debilidad", texto)
        self.assertTrue(c.analizado)
        c.enemigo_hp = 50
        c.parchar(lambda: True)
        self.assertEqual(c.enemigo_hp, 40)
        self.assertFalse(c.capturar())
        c2 = self._combate(rng=random.Random(1))
        c2.enemigo_hp = 10
        self.assertTrue(c2.capturar())
        self.assertEqual(c2.terminado, "captura")

    def test_artefactos_danan_al_heroe_y_sepueden_neutralizar(self):
        from app.dominio.combate import Combate

        artefactos = ["update.exe", "imagen.jpg.exe", "factura.pdf.exe",
                      "README.txt", "config.ini"]
        arena = {"sanos": 12, "artefactos": 0}

        def medir_sanos():
            return arena["sanos"], 12

        def medir_artefactos():
            return arena["artefactos"]

        c = Combate("trojan", medir_sanos=medir_sanos,
                    medir_artefactos=medir_artefactos)
        arena["artefactos"] = len(artefactos)
        self.assertEqual(c.heroe_hp, 71)

        def limpiar():
            arena["artefactos"] = 0
            return True

        dano = c.atacar(limpiar)
        self.assertEqual(dano, 25)

    def test_telemetria_sin_limite_de_turnos(self):
        c = self._combate()
        t0 = c.telemetria()
        self.assertEqual(t0["archivos"], 0)
        self.assertFalse(t0["persistencia"])
        c.turno_enemigo(lambda: None)
        t1 = c.telemetria()
        self.assertTrue(t1["persistencia"])
        self.assertGreaterEqual(t1["ruido"], 15)
        for _ in range(12):
            c.analizar()
        self.assertIsNone(c.terminado)

    def test_derrota_con_arena_destruida(self):
        c = self._combate()

        def _arrasar():
            for f in os.listdir(self.paths.lab_dir):
                os.remove(os.path.join(self.paths.lab_dir, f))
            return True

        c.turno_enemigo(_arrasar)
        self.assertEqual(c.terminado, "derrota")


if __name__ == "__main__":
    unittest.main()
