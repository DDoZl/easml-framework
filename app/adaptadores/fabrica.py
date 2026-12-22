"""Composición de dependencias: único lugar que cablea adaptadores concretos."""

from app.adaptadores.catalogo_json import cargar_catalogo
from app.adaptadores.disco import LabDisco, RepoProgresoSQLite
from app.adaptadores.proceso import EjecutorProcesos
from app.aplicacion.servicios import ServicioLaboratorio


def crear_servicio() -> ServicioLaboratorio:
    return ServicioLaboratorio(
        catalogo=cargar_catalogo(),
        lab=LabDisco(),
        ejecutor=EjecutorProcesos(),
        repo=RepoProgresoSQLite(),
    )
