"""Catálogo de módulos: espejo tipado de `data/catalogo.json` (contrato v1).

La fuente de verdad es el JSON; este módulo solo le da tipos y consultas.
Ninguna UI ni otro lenguaje depende de estas clases: depende del contrato.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Modulo:
    num: str
    slug: str
    script: str          # archivo de simulación, ej. "ransomware.py"
    defensa: str         # archivo de defensa (explícito en el JSON)
    defensa_nombre: str  # nombre visible de la defensa
    cia: str
    cis: str
    url: str
    alias: str = ""
    era: str = ""
    dificultad: int = 1
    orden: int = 0
    salon: str = ""
    core: bool = False   # activo por defecto (False = DLC)
    runtime: str = "python"
    protocolo: str = "lab-script-v1"

    @property
    def meta(self) -> dict:
        """Compat: metadatos de juego como dict (alias/era/dificultad/orden/salon)."""
        return {
            "alias": self.alias, "era": self.era,
            "dificultad": self.dificultad, "orden": self.orden,
            "salon": self.salon,
        }


class Catalogo:
    """Colección ordenada de módulos (orden CIS del JSON = orden de lista)."""

    def __init__(self, modulos: list[Modulo]):
        self.modulos = list(modulos)
        self._por_slug = {m.slug: m for m in self.modulos}

    def __len__(self) -> int:
        return len(self.modulos)

    def __iter__(self):
        return iter(self.modulos)

    def por_slug(self, slug: str) -> Modulo:
        return self._por_slug[slug]

    def slug_de(self, indice: int) -> str:
        return self.modulos[indice].slug

    def es_core(self, slug: str) -> bool:
        return self._por_slug[slug].core

    def orden_campana(self) -> list[str]:
        """Slugs en orden pedagógico de juego (tutorial primero)."""
        return [m.slug for m in sorted(self.modulos, key=lambda m: m.orden)]

    def modulos_por_mundo(self) -> dict[str, list[str]]:
        """Slugs agrupados por pilar CIA, en orden de campaña."""
        mundos: dict[str, list[str]] = {}
        for m in self.modulos:
            mundos.setdefault(m.cia, []).append(m.slug)
        for slugs in mundos.values():
            slugs.sort(key=lambda s: self._por_slug[s].orden)
        return mundos
