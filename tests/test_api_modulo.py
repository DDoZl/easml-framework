"""Contador dinámico de descargas del servidor origen de payload (trojan)."""

import http.client
import json
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))


class OrigenPayloadTests(unittest.TestCase):
    def setUp(self):
        from api_servers.modulo_api_base import EstadoModulo, crear_handler

        self.estado = EstadoModulo("trojan", "Troyano (ZEUS)")
        self.servidor = ThreadingHTTPServer(
            ("localhost", 0), crear_handler(self.estado, 8005)
        )
        self.puerto = self.servidor.server_address[1]
        self.hilo = threading.Thread(
            target=self.servidor.serve_forever, daemon=True
        )
        self.hilo.start()

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        self.hilo.join(timeout=2)

    def _pedir(self, metodo, ruta):
        con = http.client.HTTPConnection("localhost", self.puerto, timeout=5)
        try:
            con.request(metodo, ruta)
            resp = con.getresponse()
            cuerpo = resp.read()
            cabeceras = {k.lower(): v for k, v in resp.getheaders()}
            return resp.status, cabeceras, cuerpo
        finally:
            con.close()

    def test_chip_y_js_dinamico_en_portada_origen(self):
        status, headers, body = self._pedir("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("cache-control"), "no-store")
        html = body.decode("utf-8")
        self.assertIn('id="chip-descargas"', html)
        self.assertIn('id="descargas-valor"', html)
        self.assertIn("DESCARGAS SIMULADAS:", html)
        self.assertIn("X-EASML-Descargas", html)
        self.assertIn("fetch(enlace.href", html)

    def test_descarga_incrementa_cabecera_y_manifiesto(self):
        status, headers, body = self._pedir("GET", "/api/v1/payload")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("cache-control"), "no-store")
        self.assertEqual(json.loads(body)["descargas"], 0)

        status, headers, body = self._pedir(
            "GET", "/api/v1/payload/factura_2026.pdf.exe"
        )
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("x-easml-descargas"), "1")
        self.assertEqual(headers.get("cache-control"), "no-store")
        self.assertIn(b"TROJAN_PAYLOAD_SIMULATION", body)

        status, headers, body = self._pedir(
            "GET", "/api/v1/payload/factura_2026.pdf.exe"
        )
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("x-easml-descargas"), "2")

        status, headers, body = self._pedir("GET", "/api/v1/payload")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["descargas"], 2)

        status, _, _ = self._pedir("GET", "/api/v1/payload/no-existe.exe")
        self.assertEqual(status, 404)
        status, _, body = self._pedir("GET", "/api/v1/payload")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["descargas"], 2)


if __name__ == "__main__":
    unittest.main()
