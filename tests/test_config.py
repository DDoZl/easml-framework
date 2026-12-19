"""Catálogo JSON (data/catalogo.json): slugs, core/DLC, orden, alias."""

import os
import unittest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _catalogo():
    from app.adaptadores.catalogo_json import cargar_catalogo
    return cargar_catalogo()


class ConfigJuegoTests(unittest.TestCase):
    def test_meta_cubre_los_14_slugs(self):
        cat = _catalogo()
        slugs = [m.slug for m in cat.modulos]
        self.assertEqual(len(slugs), 14)
        self.assertEqual(len(set(slugs)), 14)
        for m in cat.modulos:
            self.assertTrue(m.meta["alias"])

    def test_core_6_dlc_8(self):
        cat = _catalogo()
        core = sorted(m.slug for m in cat.modulos if m.core)
        self.assertEqual(len(core), 6)
        self.assertEqual(
            core,
            ["cryptominer", "keylogger", "ransomware", "trojan", "wiper", "worm"],
        )
        self.assertTrue(cat.es_core("trojan"))
        self.assertFalse(cat.es_core("rootkit"))
        campana = cat.orden_campana()
        self.assertEqual(len(campana), 14)
        self.assertEqual(campana[0], "trojan")  # tutorial primero
        self.assertEqual(len(set(campana)), 14)

    def test_alias_sin_numeros_y_mundo_coherente(self):
        for m in _catalogo().modulos:
            self.assertTrue(m.alias and len(m.alias) >= 3)
            self.assertNotIn("CIS", m.alias)
            self.assertIn(m.era, ("oxido", "cinta", "neon", "nube"))
            self.assertIn(m.dificultad, (1, 2, 3))
            self.assertTrue(m.salon)
        self.assertEqual(_catalogo().por_slug("trojan").alias, "EISENHORSE")

    def test_defensa_existe_en_disco(self):
        for m in _catalogo().modulos:
            self.assertTrue(m.defensa.endswith(".py"), m.defensa)
            self.assertTrue(m.script.endswith(".py"), m.script)
            ruta = os.path.join(_REPO_ROOT, "modulos", m.slug, m.defensa)
            self.assertTrue(os.path.isfile(ruta), f"falta {ruta}")
            ruta_sim = os.path.join(_REPO_ROOT, "modulos", m.slug, m.script)
            self.assertTrue(os.path.isfile(ruta_sim), f"falta {ruta_sim}")

    def test_mundos_suman_14(self):
        mundos = _catalogo().modulos_por_mundo()
        self.assertEqual(
            set(mundos),
            {"Confidencialidad", "Integridad", "Disponibilidad"},
        )
        total = sum(len(v) for v in mundos.values())
        self.assertEqual(total, 14)


if __name__ == "__main__":
    unittest.main()
