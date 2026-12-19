import os
import subprocess
import sys
import unittest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

# Derivada del catálogo (data/catalogo.json): un módulo nuevo se registra ahí
# y el smoke lo cubre sin tocar este archivo.
from app.adaptadores.catalogo_json import cargar_catalogo  # noqa: E402

MODULOS = [(m.slug, m.script, m.defensa) for m in cargar_catalogo().modulos]


def _run_script(relative_path, timeout=30):
    cmd = [sys.executable, os.path.join(_REPO_ROOT, relative_path), "--help"]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=_REPO_ROOT,
    )
    return result


class TestArchivosExistentes(unittest.TestCase):
    def test_lab_setup_exists(self):
        path = os.path.join(_REPO_ROOT, "core", "lab_setup.py")
        self.assertTrue(os.path.isfile(path), f"No existe: {path}")

    def test_gui_entry_exists(self):
        path = os.path.join(_REPO_ROOT, "app", "__main__.py")
        self.assertTrue(os.path.isfile(path), f"No existe: {path}")

    def test_gui_config_exists(self):
        path = os.path.join(_REPO_ROOT, "data", "catalogo.json")
        self.assertTrue(os.path.isfile(path), f"No existe: {path}")

    def test_gui_styles_exists(self):
        path = os.path.join(_REPO_ROOT, "app", "adaptadores", "tk", "theme.py")
        self.assertTrue(os.path.isfile(path), f"No existe: {path}")

    def test_common_utils_exists(self):
        path = os.path.join(_REPO_ROOT, "modulos", "common", "utils.py")
        self.assertTrue(os.path.isfile(path), f"No existe: {path}")

    def test_common_paths_exists(self):
        path = os.path.join(_REPO_ROOT, "modulos", "common", "paths.py")
        self.assertTrue(os.path.isfile(path), f"No existe: {path}")


class TestSimulacionHelp(unittest.TestCase):
    pass


class TestDefensaHelp(unittest.TestCase):
    pass


for _carpeta, _sim, _def in MODULOS:

    def _make_sim_test(carpeta, sim):
        def test(self):
            rel = os.path.join("modulos", carpeta, sim)
            result = _run_script(rel)
            self.assertEqual(
                result.returncode, 0,
                f"{sim} --help fallo (exit {result.returncode}):\n{result.stderr}"
            )
        return test

    def _make_def_test(carpeta, defensa):
        def test(self):
            rel = os.path.join("modulos", carpeta, defensa)
            result = _run_script(rel)
            self.assertEqual(
                result.returncode, 0,
                f"{defensa} --help fallo (exit {result.returncode}):\n{result.stderr}"
            )
        return test

    test_name_sim = f"test_{_carpeta}_simulacion"
    setattr(TestSimulacionHelp, test_name_sim, _make_sim_test(_carpeta, _sim))

    test_name_def = f"test_{_carpeta}_defensa"
    setattr(TestDefensaHelp, test_name_def, _make_def_test(_carpeta, _def))


class TestLabSetup(unittest.TestCase):
    def test_lab_setup_clean(self):
        cmd = [sys.executable, os.path.join(_REPO_ROOT, "core", "lab_setup.py"), "--clean"]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=_REPO_ROOT,
        )
        self.assertEqual(
            result.returncode, 0,
            f"lab_setup.py --clean fallo (exit {result.returncode}):\n{result.stderr}"
        )


if __name__ == "__main__":
    unittest.main()
