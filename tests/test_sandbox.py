"""Caracterización sandbox de los pilotos del protocolo lab-script-v1.

Por módulo: setup -> simulación (deja artefacto/daño) -> defensa (restaura)
-> --clean. Corre los scripts como procesos reales contra un `EASML_HOME`
temporal; es la red de seguridad para migrar módulos al runtime común.
"""

import os
import shutil
import subprocess
import sys
import unittest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class SandboxPilotosTests(unittest.TestCase):
    def setUp(self):
        self.home = os.path.join(_REPO_ROOT, ".tmp-sandbox")
        if os.path.isdir(self.home):
            shutil.rmtree(self.home)
        os.makedirs(self.home)
        os.environ["EASML_HOME"] = self.home
        os.environ["EASML_RITMO"] = "0"
        self._run("core/lab_setup.py")

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        os.environ.pop("EASML_HOME", None)
        os.environ.pop("EASML_RITMO", None)

    def _run(self, rel: str, *args: str) -> subprocess.CompletedProcess:
        env = dict(os.environ)
        return subprocess.run(
            [sys.executable, os.path.join(_REPO_ROOT, rel), *args],
            capture_output=True, text=True, timeout=120, cwd=_REPO_ROOT, env=env,
        )

    def _sanos(self) -> tuple[int, int]:
        from app.adaptadores.disco import LabDisco
        return LabDisco().medir_sanos()

    def _lab(self, *partes: str) -> str:
        return os.path.join(self.home, "directorio_pruebas", *partes)

    def test_keylogger_sim_y_defensa(self):
        sim = self._run("modulos/keylogger/keylogger.py")
        self.assertEqual(sim.returncode, 0, sim.stderr[-2000:])
        self.assertTrue(os.path.isfile(self._lab("keylog.log")))
        defensa = self._run("modulos/keylogger/cazador_de_amenazas.py")
        self.assertEqual(defensa.returncode, 0, defensa.stderr[-2000:])
        # Conducta actual: el escaneo analiza pero no borra; borra --clean.
        self.assertTrue(os.path.isfile(self._lab("keylog.log")))
        clean = self._run("modulos/keylogger/cazador_de_amenazas.py", "--clean")
        self.assertEqual(clean.returncode, 0, clean.stderr[-2000:])
        self.assertFalse(os.path.isfile(self._lab("keylog.log")))

    def test_ransomware_restaura_integridad(self):
        self.assertEqual(self._sanos(), (12, 12))
        sim = self._run("modulos/ransomware/ransomware.py")
        self.assertEqual(sim.returncode, 0, sim.stderr[-2000:])
        sanos, total = self._sanos()
        self.assertLess(sanos, total)
        defensa = self._run("modulos/ransomware/respuesta_a_incidentes.py")
        self.assertEqual(defensa.returncode, 0, defensa.stderr[-2000:])
        self.assertEqual(self._sanos(), (12, 12))
        clean = self._run("modulos/ransomware/ransomware.py", "--clean")
        self.assertEqual(clean.returncode, 0, clean.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
