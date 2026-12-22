"""Progreso de campaña: reglas puras + persistencia SQLite separada de la arena."""

import json
import os
import sqlite3
import unittest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ProgresoTests(unittest.TestCase):
    def setUp(self):
        self.home = os.path.join(_REPO_ROOT, ".tmp-progreso")
        os.environ["EASML_HOME"] = self.home
        os.makedirs(self.home, exist_ok=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.home, ignore_errors=True)
        del os.environ["EASML_HOME"]

    def _lab_data(self, nombre: str) -> str:
        return os.path.join(self.home, "lab_data", nombre)

    def test_ciclo_minijefe_cien_desbloquea_sombra(self):
        from app.adaptadores.disco import RepoProgresoSQLite
        repo = RepoProgresoSQLite()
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
        self.assertTrue(os.path.isfile(self._lab_data("easml.db")))

    def test_reset_no_toca_arena(self):
        from app.adaptadores.disco import RepoProgresoSQLite
        repo = RepoProgresoSQLite()
        p = repo.cargar()
        p.marcar_escena("trojan", "setup")
        repo.guardar(p)
        repo.reset()
        p2 = repo.cargar()
        self.assertEqual(p2.escenas, {})
        self.assertEqual(p2.sombra, [])
        self.assertFalse(p2.megajefe)
        self.assertFalse(p2.panteon)
        self.assertTrue(p2.sonido)

    def test_ajustes_defaults_y_roundtrip(self):
        from app.dominio.progreso import ProgresoCampania

        p = ProgresoCampania()
        self.assertTrue(p.sonido)
        self.assertEqual(p.ui_scale, 1.0)
        self.assertFalse(p.pantalla_completa)
        self.assertEqual(p.penalizacion, 0)
        # Archivo viejo sin los campos nuevos: defaults, sin romper v1.
        viejo = ProgresoCampania.desde_dict({"version": 1, "escenas": {}})
        self.assertTrue(viejo.sonido)
        self.assertEqual(viejo.ui_scale, 1.0)
        self.assertFalse(viejo.pantalla_completa)
        p.sonido, p.ui_scale, p.pantalla_completa = False, 1.2, True
        p.penalizacion = 30
        p2 = ProgresoCampania.desde_dict(p.a_dict())
        self.assertFalse(p2.sonido)
        self.assertEqual(p2.ui_scale, 1.2)
        self.assertTrue(p2.pantalla_completa)
        self.assertEqual(p2.penalizacion, 30)

    def test_siguiente_capitulo(self):
        from app.adaptadores.catalogo_json import cargar_catalogo
        from app.dominio.progreso import ProgresoCampania
        p = ProgresoCampania()
        camp = cargar_catalogo().orden_campana()
        self.assertEqual(p.siguiente_capitulo(camp), "trojan")
        p.registrar_minijefe("trojan", True, 0, 1, 2, 3)
        self.assertEqual(p.siguiente_capitulo(camp), camp[1])

    def test_migra_json_legacy_a_un_solo_sqlite(self):
        from app.adaptadores.disco import RepoProgresoSQLite

        os.makedirs(os.path.join(self.home, "lab_data"), exist_ok=True)
        legacy = {
            "version": 1,
            "escenas": {"trojan": ["simular", "setup", "setup"]},
            "minijefe": {"trojan": {"ok": True, "cien": True}},
            "megajefe": {"Integridad": True},
            "sombra": ["trojan"],
            "panteon": {"Integridad": True},
            "dlc": True,
            "anim": False,
            "sonido": False,
            "ui_scale": 1.2,
            "pantalla_completa": True,
            "penalizacion": 30,
        }
        ruta_json = self._lab_data("progreso.json")
        with open(ruta_json, "w", encoding="utf-8") as f:
            json.dump(legacy, f)

        repo = RepoProgresoSQLite()
        p = repo.cargar()
        self.assertEqual(p.escenas["trojan"], ["setup", "simular"])
        self.assertEqual(p.minijefe["trojan"], {"ok": True, "cien": True})
        self.assertEqual(p.megajefe, {"Integridad": True})
        self.assertEqual(p.sombra, ["trojan"])
        self.assertEqual(p.panteon, {"Integridad": True})
        self.assertTrue(p.dlc)
        self.assertFalse(p.anim)
        self.assertFalse(p.sonido)
        self.assertEqual(p.ui_scale, 1.2)
        self.assertTrue(p.pantalla_completa)
        self.assertEqual(p.penalizacion, 30)

        self.assertTrue(os.path.isfile(self._lab_data("easml.db")))
        self.assertFalse(os.path.exists(ruta_json))
        ruta_legacy = ruta_json + ".legacy"
        self.assertTrue(os.path.isfile(ruta_legacy))
        with open(ruta_legacy, encoding="utf-8") as f:
            self.assertEqual(json.load(f), legacy)

        # La DB es la fuente de verdad tras migrar: guardar y recargar.
        p.sonido = True
        p.marcar_escena("trojan", "defensa")
        repo.guardar(p)
        p2 = repo.cargar()
        self.assertTrue(p2.sonido)
        self.assertEqual(p2.escenas["trojan"], ["defensa", "setup", "simular"])
        self.assertEqual(p2.sombra, ["trojan"])

    def test_reset_limpia_sqlite_sin_reexportar_legacy(self):
        from app.adaptadores.disco import RepoProgresoSQLite

        os.makedirs(os.path.join(self.home, "lab_data"), exist_ok=True)
        ruta_json = self._lab_data("progreso.json")
        with open(ruta_json, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "sombra": ["trojan"]}, f)
        repo = RepoProgresoSQLite()
        repo.cargar()
        repo.reset()
        p = repo.cargar()
        self.assertEqual(p.sombra, [])
        self.assertFalse(os.path.exists(ruta_json))
        self.assertTrue(os.path.isfile(ruta_json + ".legacy"))

    def test_esquema_versionado_y_journal_delete_sin_sidecars(self):
        from app.adaptadores.disco import RepoProgresoSQLite

        repo = RepoProgresoSQLite()
        p = repo.cargar()
        p.registrar_minijefe("trojan", True, 0, 0, 1, 1)
        p.marcar_escena("trojan", "setup")
        repo.guardar(p)

        con = sqlite3.connect(self._lab_data("easml.db"))
        try:
            tablas = {
                fila[0]
                for fila in con.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            self.assertTrue({
                "schema_migrations", "progreso_meta", "escenas",
                "minijefe", "megajefe", "sombra", "panteon",
            }.issubset(tablas))
            self.assertEqual(
                con.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0],
                1,
            )
            self.assertEqual(
                con.execute("PRAGMA journal_mode").fetchone()[0].lower(),
                "delete",
            )
        finally:
            con.close()
        nombres = os.listdir(os.path.join(self.home, "lab_data"))
        self.assertIn("easml.db", nombres)
        for sidecar in ("easml.db-journal", "easml.db-wal", "easml.db-shm"):
            self.assertNotIn(sidecar, nombres)

    def test_backend_usa_sqlite_y_conserva_payload_v1(self):
        from backend import server

        server.reset_progreso()
        server.guardar_progreso({"sonido": False, "ui_scale": 1.2})
        data = server.leer_progreso()
        self.assertEqual(data["version"], 1)
        self.assertFalse(data["sonido"])
        self.assertEqual(data["ui_scale"], 1.2)
        self.assertIn("escenas", data)
        self.assertTrue(os.path.isfile(self._lab_data("easml.db")))
        self.assertFalse(os.path.exists(self._lab_data("progreso.json")))


if __name__ == "__main__":
    unittest.main()
