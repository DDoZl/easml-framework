"""Sidecar de escritorio: backend en puerto dinámico y home escribible."""

import http.client
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))


class SidecarDesktopTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="easml-sidecar-")
        self._previo = os.environ.get("EASML_HOME")
        os.environ["EASML_HOME"] = self.home

    def tearDown(self):
        if self._previo is None:
            os.environ.pop("EASML_HOME", None)
        else:
            os.environ["EASML_HOME"] = self._previo
        shutil.rmtree(self.home, ignore_errors=True)

    def test_backend_arranca_en_puerto_libre_y_escribe_en_home(self):
        from scripts.desktop_sidecar import (
            detener_servidores,
            iniciar_servidores,
            preparar_arena,
        )

        rutas = preparar_arena()
        self.assertEqual(str(rutas["lab_dir"]), os.path.join(self.home, "directorio_pruebas"))
        url, servidores = iniciar_servidores(
            "127.0.0.1", puerto_backend=0, incluir_modulos=False
        )
        try:
            puerto = int(url.rsplit(":", 1)[1])
            self.assertGreater(puerto, 0)

            def pedir(metodo, ruta):
                con = http.client.HTTPConnection("127.0.0.1", puerto, timeout=5)
                try:
                    con.request(metodo, ruta)
                    resp = con.getresponse()
                    cuerpo = resp.read()
                    return resp.status, json.loads(cuerpo or b"{}")
                finally:
                    con.close()

            status, health = pedir("GET", "/api/health")
            self.assertEqual(status, 200)
            self.assertEqual(health["status"], "healthy")

            status, catalogo = pedir("GET", "/api/catalogo")
            self.assertEqual(status, 200)
            self.assertEqual(len(catalogo), 14)

            status, progreso = pedir("POST", "/api/progreso/reset")
            self.assertEqual(status, 200)
            self.assertIn("version", progreso)
            self.assertTrue(
                os.path.isfile(os.path.join(self.home, "lab_data", "easml.db"))
            )
            self.assertTrue(
                os.path.isdir(os.path.join(self.home, "directorio_pruebas"))
            )
        finally:
            detener_servidores(servidores)


if __name__ == "__main__":
    unittest.main()
