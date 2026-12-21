"""Adaptador de sonido: assets, fallback y preferencia de UI."""

import os
import unittest


class ReproductorSonidoTests(unittest.TestCase):
    def test_assets_generados_son_wav_pcm(self):
        import wave

        for nombre in ("ui", "confirmar", "navegar", "error", "toggle"):
            ruta = os.path.join("assets", "sonidos", f"{nombre}.wav")
            self.assertTrue(os.path.isfile(ruta), ruta)
            with wave.open(ruta, "rb") as w:
                self.assertEqual(w.getnchannels(), 1)
                self.assertEqual(w.getsampwidth(), 2)
                self.assertGreater(w.getnframes(), 0)

    def test_nombre_desconocido_sin_asset_es_noop(self):
        from app.adaptadores.sonido import ReproductorSonido

        r = ReproductorSonido()
        self.assertFalse(r.reproducir("nombre-inexistente"))

    def test_fallo_del_mixer_es_noop(self):
        from app.adaptadores.sonido import ReproductorSonido

        r = ReproductorSonido()

        class MixerFallando:
            def iniciar(self):
                return False

        r.iniciar = MixerFallando().iniciar
        self.assertFalse(r.reproducir("confirmar"))

    def test_preferencia_sonido_se_respeta_en_gui(self):
        from app.adaptadores.tk.main import LaboratorioGUI

        # Sin display, el gancho se puede probar con un objeto mínimo.
        class Receptor:
            prog = type("Prog", (), {"sonido": False})()
            reproducir = []

            def reproducir_sonido(self, nombre):
                self.reproducir.append(nombre)

        receptor = Receptor()
        receptor.reproductor_sonido = type("R", (), {
            "reproducir": lambda self, nombre: receptor.reproducir.append(nombre)
        })()
        receptor.tocar_sonido = LaboratorioGUI.tocar_sonido.__get__(receptor)
        receptor.tocar_sonido("confirmar")
        self.assertEqual(receptor.reproducir, [])


if __name__ == "__main__":
    unittest.main()
