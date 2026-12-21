"""Fondo de portada (app/adaptadores/tk/fondo.py): render Pillow puro."""

import unittest
from importlib.util import find_spec

REQUIERE_PIL = find_spec("PIL") is None


@unittest.skipIf(REQUIERE_PIL, "pillow no instalado")
class FondoRenderTests(unittest.TestCase):
    def test_render_tamano_modo_y_centro(self):
        from app.adaptadores.tk.fondo import render_fondo

        img = render_fondo(320, 200)
        self.assertEqual(img.size, (320, 200))
        self.assertEqual(img.mode, "RGB")
        centro = img.getpixel((160, 100))
        esquina = img.getpixel((2, 2))
        # Viñeta: el centro es más luminoso que el borde.
        self.assertGreater(sum(centro), sum(esquina))

    def test_render_determinista(self):
        from app.adaptadores.tk.fondo import render_fondo

        self.assertEqual(render_fondo(160, 120).tobytes(),
                         render_fondo(160, 120).tobytes())


if __name__ == "__main__":
    unittest.main()
