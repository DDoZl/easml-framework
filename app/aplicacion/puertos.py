"""Puertos (interfaces) entre dominio/aplicación y el mundo exterior.

En Python son `Protocol`; el contrato real es `contracts/v1/` — cualquier
implementación (Python hoy, Rust/TS mañana) debe cumplir los mismos schemas.
"""

from dataclasses import dataclass
from typing import Callable, Protocol

from app.dominio.progreso import ProgresoCampania


@dataclass(frozen=True)
class Evento:
    """Evento del ejecutor (`contracts/v1/eventos.schema.json`)."""

    tipo: str  # "linea" | "fin" | "error"
    texto: str = ""
    codigo: int | None = None
    etiqueta: str = ""

    def a_dict(self) -> dict:
        d: dict = {"tipo": self.tipo}
        if self.texto:
            d["texto"] = self.texto
        if self.codigo is not None:
            d["codigo"] = self.codigo
        if self.etiqueta:
            d["etiqueta"] = self.etiqueta
        return d


OnEvento = Callable[[Evento], None]


class EjecutorScripts(Protocol):
    def ejecutar(self, script: str, etiqueta: str, on_evento: OnEvento) -> None:
        """Corre un script (bloqueante) emitiendo eventos."""
        ...

    def ejecutar_async(self, script: str, etiqueta: str, on_evento: OnEvento) -> bool:
        """Corre en hilo; False si ya hay una ejecución en curso."""
        ...

    def ejecutar_sync(self, script: str) -> bool:
        """Corre y retorna True si terminó con código 0."""
        ...


class LabStore(Protocol):
    def rutas(self) -> dict:
        """Rutas activas del laboratorio (lab_dir, logs_dir, ...)."""
        ...

    def ruta_recurso(self, *partes: str) -> str:
        """Ruta dentro de los recursos del bundle/repo (solo lectura)."""
        ...

    def desplegar(self) -> None:
        """Setup: copia samples a la arena."""
        ...

    def limpiar(self) -> None:
        """Limpia la arena y logs residuales (nunca el progreso)."""
        ...

    def medir_sanos(self) -> tuple[int, int]:
        """(archivos sanos, total) comparando arena contra samples."""
        ...

    def medir_artefactos(self) -> int:
        """Cantidad de archivos en arena que no pertenecen a las samples."""
        ...

    def estado_arena(self) -> tuple[int, int]:
        """(nº archivos en arena, nº logs)."""
        ...


class RepoProgreso(Protocol):
    def cargar(self) -> ProgresoCampania: ...
    def guardar(self, p: ProgresoCampania) -> None: ...
    def reset(self) -> None: ...
