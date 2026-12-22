"""Reglas y estado de la campaña (dominio puro).

La persistencia vive en `app.adaptadores.disco` (`lab_data/easml.db`, SQLite
con schema versionado) y conserva el contrato de serialización
`contracts/v1/progreso.schema.json` (`version: 1`; los datos sin versión se
aceptan como v1). La arena y el progreso nunca se tocan entre sí: reset de
arena no borra progreso y viceversa.
"""

from dataclasses import dataclass, field


@dataclass
class ProgresoCampania:
    escenas: dict = field(default_factory=dict)    # slug -> [setup|simular|defensa]
    minijefe: dict = field(default_factory=dict)   # slug -> {"ok": bool, "cien": bool}
    megajefe: dict = field(default_factory=dict)   # mundo CIA -> bool
    sombra: list = field(default_factory=list)     # slugs reclutados al 100%
    panteon: dict = field(default_factory=dict)    # mundo CIA -> True (avalancha)
    dlc: bool = False
    anim: bool = True
    sonido: bool = True            # preferencia persistente; pygame-ce reproduce assets públicos
    ui_scale: float = 1.0          # escala global de UI (theme la clampa 0.85–1.35)
    pantalla_completa: bool = False
    penalizacion: int = 0          # puntos CIS perdidos limpiando tarde/mal
    version: int = 1

    # ── Serialización (forma del contrato v1) ──────────────────────────
    def a_dict(self) -> dict:
        return {
            "version": self.version,
            "escenas": self.escenas,
            "minijefe": self.minijefe,
            "megajefe": self.megajefe,
            "sombra": self.sombra,
            "panteon": self.panteon,
            "dlc": self.dlc,
            "anim": self.anim,
            "sonido": self.sonido,
            "ui_scale": self.ui_scale,
            "pantalla_completa": self.pantalla_completa,
            "penalizacion": self.penalizacion,
        }

    @classmethod
    def desde_dict(cls, data: dict) -> "ProgresoCampania":
        p = cls()
        if isinstance(data, dict):
            for campo in ("escenas", "minijefe", "megajefe", "sombra",
                          "panteon", "dlc", "anim", "sonido", "ui_scale",
                          "pantalla_completa", "penalizacion", "version"):
                if campo in data:
                    setattr(p, campo, data[campo])
        return p

    # ── Reglas ─────────────────────────────────────────────────────────
    def marcar_escena(self, slug: str, escena: str) -> None:
        hechas = set(self.escenas.get(slug, []))
        hechas.add(escena)
        self.escenas[slug] = sorted(hechas)

    def registrar_minijefe(self, slug: str, aprobado: bool, pistas: int,
                           fallos: int, correctas: int, total: int) -> bool:
        """Registra el minijefe (quiz). Retorna True si es 100% nuevo."""
        cien = (aprobado and pistas == 0 and fallos == 0
                and total > 0 and correctas == total)
        anterior = self.minijefe.get(slug, {})
        self.minijefe[slug] = {
            "ok": anterior.get("ok", False) or aprobado,
            "cien": anterior.get("cien", False) or cien,
        }
        if cien and slug not in self.sombra:
            self.sombra.append(slug)
        return cien and not anterior.get("cien", False)

    def registrar_megajefe(self, mundo: str) -> None:
        self.megajefe[mundo] = True

    def porcentaje_mundo(self, slugs_mundo: list[str]) -> int:
        if not slugs_mundo:
            return 0
        ok = sum(1 for s in slugs_mundo if self.minijefe.get(s, {}).get("ok"))
        return round(ok / len(slugs_mundo) * 100)

    def siguiente_capitulo(self, campana: list[str]) -> str:
        for slug in campana:
            if not self.minijefe.get(slug, {}).get("ok"):
                return slug
        return campana[-1]
