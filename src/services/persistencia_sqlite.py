"""Persistencia SQLite con consultas parametrizadas e importacion inicial de JSON."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any

from src.services.excepciones import EntidadDuplicada

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"

_COLUMNAS = {
    "usuarios": ("id", "nombre", "email", "contrasena"),
    "cursos": ("id", "nombre", "semestre"),
    "proyectos": ("id", "nombre", "descripcion", "estado", "fecha"),
    "matriculas": ("id_matricula", "id_usuario", "id_curso", "fecha"),
    "miembros": ("id_miembro", "id_proyecto", "id_usuario", "rol"),
    "tareas": ("id_tarea", "id_proyecto", "id_usuario", "titulo", "descripcion", "hito",
               "fecha_limite", "estado", "motivo_rechazo"),
    "feedback": (
        "id_feedback", "id_usuario", "satisfaccion", "facilidad",
        "recomendacion", "area", "comentario", "fecha",
    ),
}

_ESQUEMA = (
    """CREATE TABLE usuarios (
        id TEXT PRIMARY KEY NOT NULL, nombre TEXT NOT NULL,
        email TEXT NOT NULL, contrasena TEXT NOT NULL DEFAULT ''
    )""",
    """CREATE TABLE cursos (
        id TEXT PRIMARY KEY NOT NULL, nombre TEXT NOT NULL, semestre TEXT
    )""",
    """CREATE TABLE proyectos (
        id TEXT PRIMARY KEY NOT NULL, nombre TEXT NOT NULL, descripcion TEXT NOT NULL,
        estado TEXT NOT NULL DEFAULT 'Activo', fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE matriculas (
        id_matricula TEXT PRIMARY KEY NOT NULL,
        id_usuario TEXT NOT NULL REFERENCES usuarios(id),
        id_curso TEXT NOT NULL REFERENCES cursos(id),
        fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (id_usuario, id_curso)
    )""",
    """CREATE TABLE miembros (
        id_miembro TEXT PRIMARY KEY NOT NULL,
        id_proyecto TEXT NOT NULL REFERENCES proyectos(id),
        id_usuario TEXT NOT NULL REFERENCES usuarios(id),
        rol TEXT NOT NULL,
        UNIQUE (id_proyecto, id_usuario)
    )""",
)


_ESQUEMA_TAREAS = """
    CREATE TABLE tareas (
        id_tarea TEXT PRIMARY KEY NOT NULL,
        id_proyecto TEXT NOT NULL,
        id_usuario TEXT NOT NULL,
        titulo TEXT NOT NULL,
        descripcion TEXT NOT NULL,
        hito TEXT NOT NULL,
        fecha_limite TEXT NOT NULL,
        estado TEXT NOT NULL CHECK (estado IN ('Pendiente', 'En progreso', 'En revisión', 'Finalizada')),
        FOREIGN KEY (id_proyecto, id_usuario) REFERENCES miembros(id_proyecto, id_usuario)
    )
"""


def actualizar_estado_tarea(
    id_tarea: str, anterior: str, estado: str, motivo_rechazo: str | None,
) -> bool:
    with _conexion() as conexion:
        resultado = conexion.execute(
            """UPDATE tareas SET estado = ?, motivo_rechazo = COALESCE(?, motivo_rechazo)
               WHERE id_tarea = ? AND estado = ?""",
            (estado, motivo_rechazo, id_tarea, anterior),
        )
        return resultado.rowcount == 1


@contextmanager
def _conexion():
    with closing(sqlite3.connect(_DATA_DIR / "lettuce_tracker.sqlite3")) as conexion:
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA foreign_keys = ON")
        with conexion:
            yield conexion


def _validar_columnas(nombre: str, columnas) -> None:
    permitidas = _COLUMNAS[nombre]
    if any(columna not in permitidas for columna in columnas):
        raise ValueError(f"Columna desconocida para {nombre}.")


def _insertar(conexion, nombre, registro):
    _validar_columnas(nombre, registro)
    columnas = ", ".join(registro)
    parametros = ", ".join("?" for _ in registro)
    conexion.execute(
        f"INSERT INTO {nombre} ({columnas}) VALUES ({parametros})",
        tuple(registro.values()),
    )


def agregar_registro(nombre: str, registro: dict[str, Any]) -> None:
    try:
        with _conexion() as conexion:
            _insertar(conexion, nombre, registro)
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorcode in (sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY, sqlite3.SQLITE_CONSTRAINT_UNIQUE):
            entidad = {
                "proyectos": "Proyecto",
                "matriculas": "Matricula",
                "tareas": "Tarea",
                "feedback": "Feedback",
            }[nombre]
            raise EntidadDuplicada(entidad, registro[_COLUMNAS[nombre][0]]) from error
        raise


def guardar_miembro(registro: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    with _conexion() as conexion:
        conexion.execute("BEGIN IMMEDIATE")
        anterior = conexion.execute(
            "SELECT id_miembro FROM miembros WHERE id_proyecto = ? AND id_usuario = ?",
            (registro["id_proyecto"], registro["id_usuario"]),
        ).fetchone()
        if anterior is None:
            _insertar(conexion, "miembros", registro)
            return registro, True

        id_miembro = anterior["id_miembro"]
        conexion.execute(
            "UPDATE miembros SET rol = ? WHERE id_miembro = ?",
            (registro["rol"], id_miembro),
        )
        return {**registro, "id_miembro": id_miembro}, False


def buscar_registros(
    nombre: str, filtros: dict[str, str] | None = None
) -> list[dict[str, Any]]:
    filtros = filtros or {}
    _validar_columnas(nombre, filtros)
    consulta = f"SELECT * FROM {nombre}"
    if filtros:
        consulta += " WHERE " + " AND ".join(f"{campo} = ?" for campo in filtros)
    with _conexion() as conexion:
        return [dict(fila) for fila in conexion.execute(consulta, tuple(filtros.values()))]


def cargar_coleccion(nombre: str) -> list[dict[str, Any]]:
    return buscar_registros(nombre)


def buscar_registro(nombre: str, campo: str, valor: str) -> dict[str, Any] | None:
    filas = buscar_registros(nombre, {campo: valor})
    return filas[0] if filas else None


def revocar_token(jti: str, expires_at: int) -> None:
    """Marca un JWT como revocado hasta que expire."""
    with _conexion() as conexion:
        conexion.execute(
            "DELETE FROM revoked_tokens WHERE expires_at <= CAST(strftime('%s', 'now') AS INTEGER)"
        )
        conexion.execute(
            "INSERT OR REPLACE INTO revoked_tokens (jti, expires_at) VALUES (?, ?)",
            (jti, expires_at),
        )


def token_revocado(jti: str, ahora: int) -> bool:
    """Indica si el JWT sigue dentro de su periodo de revocación."""
    with _conexion() as conexion:
        return conexion.execute(
            "SELECT 1 FROM revoked_tokens WHERE jti = ? AND expires_at > ?",
            (jti, ahora),
        ).fetchone() is not None


def inicializar_datos_semilla() -> None:
    """Crea el esquema e importa los archivos existentes en una sola transaccion."""
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    with _conexion() as conexion:
        conexion.execute("BEGIN IMMEDIATE")
        version = conexion.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            _importar_datos_iniciales(conexion)
        if version < 2:
            conexion.execute(_ESQUEMA_TAREAS)
            conexion.execute("CREATE INDEX tareas_por_proyecto ON tareas (id_proyecto)")
        if version < 3:
            conexion.execute("ALTER TABLE tareas ADD COLUMN motivo_rechazo TEXT")
            conexion.execute("PRAGMA user_version = 3")
            version = 3
        if version < 4:
            conexion.execute(
                """CREATE TABLE IF NOT EXISTS feedback (
                    id_feedback TEXT PRIMARY KEY NOT NULL,
                    id_usuario TEXT NOT NULL REFERENCES usuarios(id),
                    satisfaccion INTEGER NOT NULL CHECK (satisfaccion BETWEEN 1 AND 5),
                    facilidad INTEGER NOT NULL CHECK (facilidad BETWEEN 1 AND 5),
                    recomendacion INTEGER NOT NULL CHECK (recomendacion BETWEEN 0 AND 10),
                    area TEXT NOT NULL CHECK (area IN ('general', 'proyectos', 'tareas', 'matriculas')),
                    comentario TEXT NOT NULL DEFAULT '',
                    fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            conexion.execute(
                "CREATE INDEX IF NOT EXISTS feedback_por_usuario ON feedback (id_usuario)"
            )
            conexion.execute("PRAGMA user_version = 4")
            version = 4
        if version < 5:
            conexion.execute(
                """CREATE TABLE IF NOT EXISTS revoked_tokens (
                    jti TEXT PRIMARY KEY NOT NULL,
                    expires_at INTEGER NOT NULL
                )"""
            )
            conexion.execute("PRAGMA user_version = 5")


def _importar_datos_iniciales(conexion) -> None:

    for sentencia in _ESQUEMA:
        conexion.execute(sentencia)

    semillas = _semillas()
    for nombre in ("usuarios", "cursos", "proyectos", "matriculas", "miembros"):
        columnas = _COLUMNAS[nombre]
        archivo = _DATA_DIR / f"{nombre}.json"
        registros = (
            json.loads(archivo.read_text(encoding="utf-8"))
            if archivo.exists()
            else semillas.get(nombre, [])
        )
        for registro in registros:
            _insertar(conexion, nombre, {
                columna: registro[columna] for columna in columnas if columna in registro
            })


def _semillas():
    usuarios = [
        {
            "id": "USR001",
            "nombre": "Nicolas Urbina",
            "email": "nurbina@alumnos.utalca.cl",
            "contrasena": "nurbina123",
        },
        {
            "id": "USR002",
            "nombre": "Cristian Aliaga",
            "email": "caliaga@alumnos.utalca.cl",
            "contrasena": "Cristiano123",
        },
        {
            "id": "USR003",
            "nombre": "Alan Muñoz",
            "email": "amunoz@alumnos.utalca.cl",
            "contrasena": "Alanys20",
        },
    ]
    cursos = [
        {"id": "CUR001", "nombre": "Diseño de Software", "semestre": "2026-2"},
        {"id": "CUR002", "nombre": "Ingeniería de Software", "semestre": "2026-2"},
    ]
    return {"usuarios": usuarios, "cursos": cursos}
