"""Adaptador de disco: rutas del laboratorio y persistencia de progreso.

Implementa `LabStore` y `RepoProgreso` sobre `modulos.common.paths` y
`core.lab_setup`. Es el candidato natural a extracción futura (Rust)
detrás de los mismos puertos: setup/clean/medición de salud son operaciones
de filesystem confinadas.
"""

import json
import os

from app.dominio.progreso import ProgresoCampania
from modulos.common.paths import (
    base_recursos,
    ensure_lab_data_dirs,
    find_lab_data_dir,
    resolve_lab_paths,
)

TIMEOUT_SEGUNDOS = 120  # espejo del timeout del ejecutor de procesos


class LabDisco:
    """LabStore: arena, samples, rutas y medición de integridad."""

    def rutas(self) -> dict:
        return resolve_lab_paths()

    def ruta_recurso(self, *partes: str) -> str:
        return os.path.join(base_recursos(), *partes)

    def desplegar(self) -> None:
        from core.lab_setup import deploy_sandbox
        deploy_sandbox(ensure_lab_data_dirs())

    def limpiar(self) -> None:
        from core.lab_setup import clean_lab
        clean_lab(ensure_lab_data_dirs())

    def medir_sanos(self) -> tuple[int, int]:
        """(sanos, total) comparando la arena contra las samples."""
        from core.lab_setup import GENERATOR_MAP
        from modulos.common.utils import hash_file

        rutas = resolve_lab_paths()
        sanos = 0
        total = 0
        for nombre in GENERATOR_MAP:
            total += 1
            arena = os.path.join(rutas["lab_dir"], nombre)
            muestra = os.path.join(rutas["samples_dir"], nombre)
            if (os.path.isfile(arena) and os.path.isfile(muestra)
                    and hash_file(arena) == hash_file(muestra)):
                sanos += 1
        return sanos, total

    def medir_artefactos(self) -> int:
        """Cantidad de archivos en la arena que no son samples (artefactos del bicho)."""
        from core.lab_setup import GENERATOR_MAP

        rutas = resolve_lab_paths()
        if not os.path.isdir(rutas["lab_dir"]):
            return 0
        nombres_samples = set(GENERATOR_MAP)
        return sum(1 for f in os.listdir(rutas["lab_dir"])
                   if os.path.isfile(os.path.join(rutas["lab_dir"], f))
                   and f not in nombres_samples)

    def estado_arena(self) -> tuple[int, int]:
        rutas = resolve_lab_paths()
        dir_lab, dir_logs = rutas["lab_dir"], rutas["logs_dir"]
        archivos = (len([f for f in os.listdir(dir_lab)
                         if os.path.isfile(os.path.join(dir_lab, f))])
                    if os.path.isdir(dir_lab) else 0)
        logs = (len([f for f in os.listdir(dir_logs) if f.endswith(".log")])
                if os.path.isdir(dir_logs) else 0)
        return archivos, logs


class RepoProgresoJSON:
    """RepoProgreso: `lab_data/progreso.json` atómico, contrato v1."""

    def _ruta(self) -> str:
        return os.path.join(find_lab_data_dir(), "progreso.json")

    def cargar(self) -> ProgresoCampania:
        try:
            with open(self._ruta(), "r", encoding="utf-8") as f:
                return ProgresoCampania.desde_dict(json.load(f))
        except (OSError, ValueError):
            return ProgresoCampania()

    def guardar(self, p: ProgresoCampania) -> None:
        os.makedirs(find_lab_data_dir(), exist_ok=True)
        tmp = self._ruta() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(p.a_dict(), f, ensure_ascii=False, indent=2)
        os.replace(tmp, self._ruta())

    def reset(self) -> None:
        if os.path.isfile(self._ruta()):
            os.remove(self._ruta())
