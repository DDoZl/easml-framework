"""Servicios de aplicación: orquestan dominio + puertos para cualquier UI.

Tk hoy y una UI TS mañana consumen lo mismo: catálogo, rutas de scripts,
ejecución con eventos, persistencia de progreso y fábrica de combate.
"""

import os

from app.aplicacion.puertos import EjecutorScripts, LabStore, OnEvento, RepoProgreso
from app.dominio.catalogo import Catalogo, Modulo
from app.dominio.combate import Combate


class ServicioLaboratorio:
    def __init__(self, catalogo: Catalogo, lab: LabStore,
                 ejecutor: EjecutorScripts, repo: RepoProgreso):
        self.catalogo = catalogo
        self.lab = lab
        self.ejecutor = ejecutor
        self.repo = repo

    # ── Catálogo / rutas ───────────────────────────────────────────────
    def modulos(self) -> list[Modulo]:
        return self.catalogo.modulos

    def modulo(self, slug: str) -> Modulo:
        return self.catalogo.por_slug(slug)

    def ruta_setup(self) -> str:
        return self.lab.ruta_recurso("core", "lab_setup.py")

    def rutas_scripts(self, slug: str) -> tuple[str, str]:
        m = self.catalogo.por_slug(slug)
        base = self.lab.ruta_recurso("modulos", slug)
        return (os.path.join(base, m.script), os.path.join(base, m.defensa))

    def leer_readme(self, slug: str) -> str | None:
        ruta = self.lab.ruta_recurso("modulos", slug, "README.md")
        if not os.path.isfile(ruta):
            return None
        with open(ruta, "r", encoding="utf-8") as f:
            return f.read()

    def existe_recurso(self, *partes: str) -> bool:
        return os.path.isfile(self.lab.ruta_recurso(*partes))

    # ── Ejecución ──────────────────────────────────────────────────────
    def correr(self, script: str, etiqueta: str, on_evento: OnEvento) -> bool:
        """En hilo (UI no interactiva). False si ya hay algo corriendo."""
        return self.ejecutor.ejecutar_async(script, etiqueta, on_evento)

    def correr_sync(self, script: str) -> bool:
        return self.ejecutor.ejecutar_sync(script)

    # ── Combate ────────────────────────────────────────────────────────
    def nuevo_combate(self, slug: str) -> Combate:
        return Combate(slug, medir_sanos=self.lab.medir_sanos,
                       medir_artefactos=self.lab.medir_artefactos)
