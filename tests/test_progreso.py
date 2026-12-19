"""Progreso de campaña: reglas puras + persistencia JSON separada de la arena."""

import os
import unittest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ProgresoTests(unittest.TestCase):
    def setUp(self):
        os.environ["EASML_HOME"] = os.path.join(_REPO_ROOT, ".tmp-progreso")
        os.makedirs(os.environ["EASML_HOME"], exist_ok=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(os.environ["EASML_HOME"], ignore_errors=True)
        del os.environ["EASML_HOME"]

    def test_ciclo_minijefe_cien_desbloquea_sombra(self):
        from app.adaptadores.disco import RepoProgresoJSON
        repo = RepoProgresoJSON()
        p = repo.cargar()
        self.assertFalse(p.dlc)
        self.assertEqual(p.version, 1)
        p.marcar_escena("trojan", "simular")
        self.assertIn("simular", p.escenas["trojan"])
        nuevo = p.registrar_minijefe("trojan", True, 0, 0, 3, 3)
        self.assertTrue(nuevo)
        self.assertIn("trojan", p.sombra)
        self.assertFalse(p.registrar_minijefe("trojan", True, 0, 0, 3, 3))
        self.assertEqual(p.sombra.count("trojan"), 1)
        self.assertFalse(p.registrar_minijefe("worm", True, 1, 0, 2, 2))
        self.assertNotIn("worm", p.sombra)
        self.assertTrue(p.minijefe["worm"]["ok"])
        repo.guardar(p)
        p2 = repo.cargar()
        self.assertEqual(p2.minijefe["trojan"]["cien"], True)
        self.assertEqual(p2.a_dict()["version"], 1)

    def test_reset_no_toca_arena(self):
        from app.adaptadores.disco import RepoProgresoJSON
        repo = RepoProgresoJSON()
        p = repo.cargar()
        p.marcar_escena("trojan", "setup")
        repo.guardar(p)
        repo.reset()
        p2 = repo.cargar()
        self.assertEqual(p2.escenas, {})

    def test_siguiente_capitulo(self):
        from app.adaptadores.catalogo_json import cargar_catalogo
        from app.dominio.progreso import ProgresoCampania
        p = ProgresoCampania()
        camp = cargar_catalogo().orden_campana()
        self.assertEqual(p.siguiente_capitulo(camp), "trojan")
        p.registrar_minijefe("trojan", True, 0, 1, 2, 3)
        self.assertEqual(p.siguiente_capitulo(camp), camp[1])


if __name__ == "__main__":
    unittest.main()
