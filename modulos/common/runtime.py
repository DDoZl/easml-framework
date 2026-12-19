"""Runtime común de simulaciones/defensas (protocolo `lab-script-v1`).

Estandariza el andamiaje que cada script repetía: reinicio del registro
global (crítico en modo congelado, donde el proceso se reutiliza),
`argparse` con `--help`/`--clean`, códigos de salida y esperas entre fases
controlables con `EASML_RITMO=0` (tests). La narrativa de fases de cada
amenaza se queda en su archivo: esto solo reemplaza el footer.

Contrato completo: `contracts/v1/protocolo-scripts.md`.
"""

import argparse
import os
import sys
import time
from dataclasses import dataclass

from .paths import LabPaths, ensure_lab_data_dirs
from .salida import reiniciar_registro


def preparar() -> LabPaths:
    """Reinicia el estado global y asegura `lab_data/`; retorna las rutas."""
    reiniciar_registro()
    return ensure_lab_data_dirs()


def ritmo() -> float:
    """Factor de espera entre fases (`EASML_RITMO`, defecto 1; 0 en tests)."""
    try:
        return float(os.environ.get("EASML_RITMO", "1"))
    except ValueError:
        return 1.0


@dataclass
class ContextoLab:
    """Contexto por ejecución: rutas tipadas + esperas escaladas por ritmo."""

    rutas: LabPaths

    @classmethod
    def crear(cls) -> "ContextoLab":
        return cls(rutas=preparar())

    def dormir(self, segundos: float) -> None:
        espera = segundos * ritmo()
        if espera > 0:
            time.sleep(espera)


def dispatch(ejecutar, limpiar, descripcion: str, epilogo: str | None = None,
             argv: list[str] | None = None) -> int:
    """`--help`/`--clean`/ejecutar con códigos de salida del protocolo.

    `ejecutar`/`limpiar` son callables sin argumentos (funciones del módulo
    o métodos bound de una clase `BaseThreat`/`BaseDefense`).
    """
    preparar()
    parser = argparse.ArgumentParser(description=descripcion, epilog=epilogo)
    parser.add_argument("--clean", action="store_true",
                        help="Eliminar artefactos de esta simulación/defensa")
    args = parser.parse_args(argv)
    if args.clean:
        limpiar()
    else:
        ejecutar()
    return 0


def main_script(ejecutar, limpiar, descripcion: str,
                epilogo: str | None = None) -> int:
    """Punto de entrada típico: `sys.exit(main_script(ejecutar, limpiar, ...))`."""
    return dispatch(ejecutar, limpiar, descripcion, epilogo)


__all__ = ["ContextoLab", "dispatch", "main_script", "preparar", "ritmo", "sys"]
