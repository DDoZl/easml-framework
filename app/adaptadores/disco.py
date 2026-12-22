"""Adaptador de disco: rutas del laboratorio y persistencia de progreso.

Implementa `LabStore` y `RepoProgreso` sobre `modulos.common.paths` y
`core.lab_setup`. Es el candidato natural a extracción futura (Rust)
detrás de los mismos puertos: setup/clean/medición de salud son operaciones
de filesystem confinadas.
"""

import json
import os
import sqlite3
from datetime import datetime, timezone

from app.dominio.progreso import ProgresoCampania
from modulos.common.paths import (
    base_recursos,
    ensure_lab_data_dirs,
    find_lab_data_dir,
    resolve_lab_paths,
)

TIMEOUT_SEGUNDOS = 120  # espejo del timeout del ejecutor de procesos

NOMBRE_DB = "easml.db"
NOMBRE_PROGRESO_LEGACY = "progreso.json"

_MIGRACIONES = (
    (
        1,
        (
            """
            CREATE TABLE IF NOT EXISTS progreso_meta (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                version INTEGER NOT NULL,
                dlc INTEGER NOT NULL,
                anim INTEGER NOT NULL,
                sonido INTEGER NOT NULL,
                ui_scale REAL NOT NULL,
                pantalla_completa INTEGER NOT NULL,
                penalizacion INTEGER NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS escenas (
                slug TEXT NOT NULL,
                escena TEXT NOT NULL,
                PRIMARY KEY (slug, escena)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS minijefe (
                slug TEXT PRIMARY KEY,
                ok INTEGER NOT NULL,
                cien INTEGER NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS megajefe (
                mundo TEXT PRIMARY KEY,
                ok INTEGER NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS sombra (
                slug TEXT PRIMARY KEY,
                orden INTEGER NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS panteon (
                mundo TEXT PRIMARY KEY,
                ok INTEGER NOT NULL
            )
            """,
        ),
    ),
)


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


class RepoProgresoSQLite:
    """RepoProgreso: `lab_data/easml.db` (SQLite, schema versionado).

    Un solo archivo con `journal_mode=DELETE` (sin sidecars WAL). La API
    `/api/progreso` conserva el payload JSON v1; aquí solo cambia cómo se
    guarda. Si existe un `progreso.json` heredado y la DB aún no tiene
    progreso, se migra automáticamente y el JSON se renombra a `.legacy`.
    """

    def __init__(self, ruta: str | None = None):
        self._ruta_fija = ruta

    def _ruta(self) -> str:
        if self._ruta_fija:
            return self._ruta_fija
        return os.path.join(find_lab_data_dir(), NOMBRE_DB)

    def _conectar(self) -> sqlite3.Connection:
        ruta = self._ruta()
        directorio = os.path.dirname(ruta) or "."
        os.makedirs(directorio, exist_ok=True)
        con = sqlite3.connect(ruta, timeout=5.0)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA busy_timeout = 5000")
        con.execute("PRAGMA foreign_keys = ON")
        return con

    def _asegurar_esquema(self, con: sqlite3.Connection) -> None:
        con.execute("PRAGMA journal_mode = DELETE")
        with con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL
                )
                """
            )
        aplicadas = {
            fila["version"]
            for fila in con.execute("SELECT version FROM schema_migrations")
        }
        for version, sentencias in _MIGRACIONES:
            if version in aplicadas:
                continue
            with con:
                for sentencia in sentencias:
                    con.execute(sentencia)
                con.execute(
                    "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                    (version, datetime.now(timezone.utc).isoformat()),
                )

    def _migrar_json_si_aplica(self, con: sqlite3.Connection, ruta_db: str) -> None:
        if con.execute("SELECT 1 FROM progreso_meta WHERE id = 1").fetchone():
            return
        ruta_json = os.path.join(
            os.path.dirname(ruta_db) or ".", NOMBRE_PROGRESO_LEGACY
        )
        if not os.path.isfile(ruta_json):
            return
        try:
            with open(ruta_json, "r", encoding="utf-8") as f:
                data = json.load(f)
            progreso = ProgresoCampania.desde_dict(
                data if isinstance(data, dict) else {}
            )
        except (OSError, ValueError):
            progreso = ProgresoCampania()
        with con:
            self._escribir(con, progreso)
        try:
            os.replace(ruta_json, ruta_json + ".legacy")
        except OSError:
            pass

    def _escribir(self, con: sqlite3.Connection, p: ProgresoCampania) -> None:
        try:
            version = int(p.version)
        except (TypeError, ValueError):
            version = 1
        try:
            ui_scale = float(p.ui_scale)
        except (TypeError, ValueError):
            ui_scale = 1.0
        try:
            penalizacion = int(p.penalizacion)
        except (TypeError, ValueError):
            penalizacion = 0
        con.execute(
            """
            INSERT OR REPLACE INTO progreso_meta
                (id, version, dlc, anim, sonido, ui_scale,
                 pantalla_completa, penalizacion)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                version,
                int(bool(p.dlc)),
                int(bool(p.anim)),
                int(bool(p.sonido)),
                ui_scale,
                int(bool(p.pantalla_completa)),
                penalizacion,
            ),
        )
        for sentencia in (
            "DELETE FROM escenas",
            "DELETE FROM minijefe",
            "DELETE FROM megajefe",
            "DELETE FROM sombra",
            "DELETE FROM panteon",
        ):
            con.execute(sentencia)
        escenas_por_slug = p.escenas if isinstance(p.escenas, dict) else {}
        for slug, escenas in escenas_por_slug.items():
            if not isinstance(escenas, (list, tuple, set)):
                escenas = ()
            for escena in sorted({str(e) for e in escenas}):
                con.execute(
                    "INSERT OR IGNORE INTO escenas (slug, escena) VALUES (?, ?)",
                    (str(slug), escena),
                )
        minijefes = p.minijefe if isinstance(p.minijefe, dict) else {}
        for slug, info in minijefes.items():
            info = info if isinstance(info, dict) else {}
            con.execute(
                "INSERT OR REPLACE INTO minijefe (slug, ok, cien) VALUES (?, ?, ?)",
                (
                    str(slug),
                    int(bool(info.get("ok"))),
                    int(bool(info.get("cien"))),
                ),
            )
        megajefes = p.megajefe if isinstance(p.megajefe, dict) else {}
        for mundo, ok in megajefes.items():
            con.execute(
                "INSERT OR REPLACE INTO megajefe (mundo, ok) VALUES (?, ?)",
                (str(mundo), int(bool(ok))),
            )
        sombra = p.sombra if isinstance(p.sombra, (list, tuple)) else []
        for orden, slug in enumerate(sombra):
            con.execute(
                "INSERT OR REPLACE INTO sombra (slug, orden) VALUES (?, ?)",
                (str(slug), int(orden)),
            )
        panteon = p.panteon if isinstance(p.panteon, dict) else {}
        for mundo, ok in panteon.items():
            con.execute(
                "INSERT OR REPLACE INTO panteon (mundo, ok) VALUES (?, ?)",
                (str(mundo), int(bool(ok))),
            )

    def _leer(self, con: sqlite3.Connection) -> ProgresoCampania:
        fila = con.execute("SELECT * FROM progreso_meta WHERE id = 1").fetchone()
        if fila is None:
            return ProgresoCampania()
        p = ProgresoCampania(
            version=int(fila["version"]) if fila["version"] is not None else 1,
            dlc=bool(fila["dlc"]),
            anim=bool(fila["anim"]),
            sonido=bool(fila["sonido"]),
            ui_scale=float(fila["ui_scale"]),
            pantalla_completa=bool(fila["pantalla_completa"]),
            penalizacion=int(fila["penalizacion"]),
        )
        escenas: dict = {}
        for row in con.execute("SELECT slug, escena FROM escenas ORDER BY slug, escena"):
            escenas.setdefault(row["slug"], []).append(row["escena"])
        p.escenas = escenas
        p.minijefe = {
            row["slug"]: {"ok": bool(row["ok"]), "cien": bool(row["cien"])}
            for row in con.execute("SELECT slug, ok, cien FROM minijefe ORDER BY slug")
        }
        p.megajefe = {
            row["mundo"]: bool(row["ok"])
            for row in con.execute("SELECT mundo, ok FROM megajefe ORDER BY mundo")
        }
        p.sombra = [
            row["slug"]
            for row in con.execute("SELECT slug FROM sombra ORDER BY orden, slug")
        ]
        p.panteon = {
            row["mundo"]: bool(row["ok"])
            for row in con.execute("SELECT mundo, ok FROM panteon ORDER BY mundo")
        }
        return p

    def cargar(self) -> ProgresoCampania:
        ruta = self._ruta()
        try:
            con = self._conectar()
            try:
                self._asegurar_esquema(con)
                self._migrar_json_si_aplica(con, ruta)
                return self._leer(con)
            finally:
                con.close()
        except (OSError, sqlite3.Error, ValueError):
            return ProgresoCampania()

    def guardar(self, p: ProgresoCampania) -> None:
        ruta = self._ruta()
        con = self._conectar()
        try:
            self._asegurar_esquema(con)
            self._migrar_json_si_aplica(con, ruta)
            with con:
                self._escribir(con, p)
        finally:
            con.close()

    def reset(self) -> None:
        ruta = self._ruta()
        con = self._conectar()
        try:
            self._asegurar_esquema(con)
            self._migrar_json_si_aplica(con, ruta)
            with con:
                self._escribir(con, ProgresoCampania())
        finally:
            con.close()
