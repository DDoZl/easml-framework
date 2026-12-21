"""Combate por turnos (dominio puro, testeable sin UI ni disco).

Héroe (analista) vs Bicho (malware). HP del héroe = % de archivos sanos,
inyectado por `medir_sanos` (puerto que implementa el adaptador de disco).
HP del enemigo = 100 - daño verificado: todo daño exige mejora real en la
arena (anti-trampa); sin verificación no hay daño. Los runners reales
(subprocess/runpy) los inyecta la capa de aplicación.
"""

import random
from collections.abc import Callable

DEBILIDADES = {
    "trojan": "Ingenuidad: disfrazado, pero firma conocida. ATACAR rinde +5.",
    "keylogger": "Ruido: deja keylog.log. ANALIZAR siempre lo encuentra.",
    "steganography": "Peso: la imagen crece al ocultar. Compara tamaños.",
    "backdoor": "Persistencia: busca .reg/.bat y config C2.",
    "dns_tunneling": "Volumen: miles de consultas raras en el log.",
    "fileless": "Huellas: scripts fileless_sim_*.py residuales.",
    "rootkit": "Lista oculta: process_list.txt no cuadra.",
    "supply_chain": "Hash distinto: verifica dependencias (SCA).",
    "ransomware": "Extensión .locked + nota de rescate. Aísla y restaura.",
    "wiper": "Sin rescate: la única defensa es copia previa (Setup).",
    "worm": "Nodos shareA/B/C: corta la red, limpia uno por lado.",
    "cryptominer": "CPU al 100%: config minero + stats delatan.",
    "logic_bomb": "Condición oculta: marker json + trigger.",
    "botnet": "Manada: muchos nodos, un C2. Filtra el centro.",
}

BONUS_DEBILIDAD = {"trojan", "worm", "ransomware"}


class Combate:
    """Estado de un combate. Los ejecutores se inyectan por método."""

    def __init__(self, slug: str, medir_sanos: Callable[[], tuple[int, int]],
                 rng: random.Random | None = None,
                 medir_artefactos: Callable[[], int] | None = None):
        self.slug = slug
        self._medir = medir_sanos
        self._medir_artefactos = medir_artefactos
        self.rng = rng or random.Random()
        self.enemigo_hp = 100
        self.turno = 0
        self.analizado = False
        self.terminado: str | None = None  # None | "victoria" | "derrota" | "captura" | "huida"
        self.bitacora: list[str] = []

    def _estado(self) -> tuple[int, int, int]:
        """(sanos, total_heroe, artefactos).

        total_heroe = total + artefactos: los archivos que el bicho dejó
        en la arena también caen al héroe.
        """
        sanos, total = self._medir()
        artefactos = self._medir_artefactos() if self._medir_artefactos else 0
        return sanos, total + artefactos, artefactos

    @property
    def heroe_hp(self) -> int:
        sanos, total, _artefactos = self._estado()
        return round(sanos / total * 100) if total else 0

    def _registrar(self, linea: str) -> None:
        self.bitacora.append(linea)

    def telemetria(self) -> dict:
        """Estado vivo de la amenaza para la UI (presión visible del bicho)."""
        sanos, total, artefactos = self._estado()
        ruido = min(100, self.turno * 15 + max(0, 100 - self.enemigo_hp) // 4)
        return {
            "archivos": total - sanos,
            "total": total,
            "artefactos": artefactos,
            "persistencia": self.enemigo_hp > 20 and self.turno >= 1,
            "ruido": ruido,
            "turno": self.turno,
        }

    def atacar(self, ejecutar_defensa) -> int:
        """Ejecuta la defensa real. Daño 25 si restaura, 5 si no."""
        sanos_antes, _total, artefactos_antes = self._estado()
        ok = ejecutar_defensa()
        sanos_despues, _total, artefactos_despues = self._estado()
        mejora = (sanos_despues - sanos_antes) + (artefactos_antes - artefactos_despues)
        dano = 25 if (ok and mejora > 0) else 5
        if self.slug in BONUS_DEBILIDAD and self.analizado:
            dano += 5
        self.enemigo_hp = max(0, self.enemigo_hp - dano)
        self._registrar(
            f"[ATACAR] Defensa {'restauró ' + str(mejora) + ' archivos' if mejora > 0 else 'sin restauración'}: -{dano} HP.")
        self._chequear_fin()
        return dano

    def analizar(self) -> str:
        """Escanea la arena y revela la debilidad."""
        sanos, total = self._medir()
        bonus = ""
        if not self.analizado:
            self.analizado = True
            bonus = " (próximo ATACAR +5 si explotas su debilidad)"
        pista = DEBILIDADES.get(self.slug, "Observa la arena y deduce.")
        texto = (f"[ANALIZAR] Integridad {sanos}/{total}. "
                 f"Debilidad: {pista}{bonus}")
        self._registrar(texto)
        self._chequear_fin()
        return texto

    def parchar(self, ejecutar_setup) -> int:
        """Re-despliega samples sanos. Cura héroe, -10 al enemigo."""
        ejecutar_setup()
        self.enemigo_hp = max(0, self.enemigo_hp - 10)
        self._registrar("[PARCHEAR] Arena restaurada desde samples: -10 HP rival.")
        self._chequear_fin()
        return self.heroe_hp

    def capturar(self) -> bool:
        """Solo con rival <20% HP y héroe >=50%. Éxito 70%."""
        if self.enemigo_hp >= 20 or self.heroe_hp < 50:
            self._registrar("[CAPTURAR] Falló: debilítalo bajo 20% y mantén tu integridad sobre 50%.")
            return False
        exito = self.rng.random() < 0.70
        if exito:
            self.terminado = "captura"
            self._registrar("[CAPTURAR] Purificado: el bicho se une como SOMBRA.")
        else:
            self._registrar("[CAPTURAR] Se resistió... sigue debilitándolo.")
            self._chequear_fin()
        return exito

    def turno_enemigo(self, ejecutar_amenaza) -> None:
        """El bicho contraataca con su script real."""
        if self.terminado:
            return
        self.turno += 1
        ejecutar_amenaza()
        self._registrar(f"[TURNO {self.turno}] El bicho ataca la arena...")
        if self.heroe_hp <= 0:
            self.terminado = "derrota"
            self._registrar("[DERROTA] Arena totalmente corrupta. Resetea y reintenta.")

    def _chequear_fin(self) -> None:
        if self.terminado:
            return
        if self.enemigo_hp <= 0:
            self.terminado = "victoria"
            self._registrar("[VICTORIA] Bicho neutralizado. Reclama tu minijefe en JUEGO.")
