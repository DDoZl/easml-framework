"""Reproducción de efectos de UI. Backend reemplazable, sin afectar la app."""

import os

from modulos.common.paths import base_recursos

_ARCHIVOS = {
    "ui": "assets/sonidos/ui.wav",
    "confirmar": "assets/sonidos/confirmar.wav",
    "navegar": "assets/sonidos/navegar.wav",
    "error": "assets/sonidos/error.wav",
    "toggle": "assets/sonidos/toggle.wav",
}


class ReproductorSonido:
    """pygame-ce mixer detrás de un puerto pequeño e intercambiable."""

    def __init__(self):
        self._mixer = None
        self._cache = {}
        self._iniciado = False

    def iniciar(self) -> bool:
        if self._iniciado:
            return True
        try:
            import pygame

            if pygame.mixer.get_init() is None:
                pygame.mixer.init()
            self._mixer = pygame
            self._iniciado = True
            return True
        except Exception:
            return False

    def reproducir(self, nombre: str) -> bool:
        rel = _ARCHIVOS.get(nombre)
        if rel is None:
            return False
        ruta = os.path.join(base_recursos(), rel)
        if not os.path.isfile(ruta):
            return False
        if not self.iniciar():
            return False
        try:
            sonido = self._cache.get(ruta)
            if sonido is None:
                sonido = self._mixer.mixer.Sound(ruta)
                self._cache[ruta] = sonido
            return sonido.play() is not None
        except Exception:
            return False

    def cerrar(self) -> None:
        if self._iniciado:
            try:
                self._mixer.mixer.quit()
            except Exception:
                pass
        self._cache.clear()
        self._iniciado = False
