"""
Esquemas Pydantic para validación de solicitudes y respuestas HTTP.

Módulo MD0008 — Administración de Proyectos y Usuarios.
Separa los esquemas de creación (entrada) de los de respuesta (salida)
para que el cliente no pueda manipular campos controlados por el servidor.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.models.miembro_proyecto import ROLES_PERMITIDOS


class LoginRequest(BaseModel):
    """Credenciales para el login provisional."""

    email: str = Field(..., min_length=1, max_length=254)
    contrasena: str = Field(..., min_length=1, max_length=128)

    model_config = {"extra": "forbid"}

    @field_validator("email")
    @classmethod
    def email_valido(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El correo es obligatorio.")
        return v


class LoginResponse(BaseModel):
    """Respuesta exitosa del login sin exponer la contraseña."""

    autenticado: bool
    usuario: dict[str, str | None]


class SesionResponse(BaseModel):
    """Estado de la sesión autenticada."""

    autenticado: bool
    usuario: dict[str, str | None]


class FeedbackCreate(BaseModel):
    """Respuesta de un usuario a la encuesta de experiencia."""

    satisfaccion: int = Field(ge=1, le=5)
    facilidad: int = Field(ge=1, le=5)
    recomendacion: int = Field(ge=0, le=10)
    area: Literal["general", "proyectos", "tareas", "matriculas"] = "general"
    comentario: str = Field(default="", max_length=1000)

    model_config = {"extra": "forbid"}

    @field_validator("comentario")
    @classmethod
    def comentario_sin_espacios_exteriores(cls, valor: str) -> str:
        return valor.strip()


class FeedbackResponse(BaseModel):
    """Confirmación de una respuesta guardada."""

    id_feedback: str
    fecha: str


# Esquemas de proyecto

class ProyectoCreate(BaseModel):
    """Esquema de entrada para crear un proyecto."""
    id: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Identificador único del proyecto.",
    )
    nombre: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Nombre del proyecto.",
    )
    descripcion: str = Field(
        default="",
        max_length=500,
        description="Descripción del proyecto.",
    )

    model_config = {"extra": "forbid"}

    @field_validator("id")
    @classmethod
    def id_no_solo_espacios(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El identificador no puede estar compuesto solo por espacios.")
        return v.strip()

    @field_validator("nombre")
    @classmethod
    def nombre_no_solo_espacios(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El nombre no puede estar compuesto solo por espacios.")
        return v.strip()


class ProyectoResponse(BaseModel):
    """Esquema de salida para representar un proyecto."""
    id: str
    nombre: str
    descripcion: str
    estado: str
    fecha: str


# Esquemas de matrícula

class MatriculaCreate(BaseModel):
    """Esquema de entrada para registrar una matrícula."""
    id_usuario: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Identificador del usuario a matricular.",
    )
    id_curso: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Identificador del curso.",
    )

    model_config = {"extra": "forbid"}

    @field_validator("id_usuario")
    @classmethod
    def id_usuario_valido(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El id_usuario no puede estar vacío o ser solo espacios.")
        return v.strip()

    @field_validator("id_curso")
    @classmethod
    def id_curso_valido(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El id_curso no puede estar vacío o ser solo espacios.")
        return v.strip()


class MatriculaResponse(BaseModel):
    """Esquema de salida para representar una matrícula."""
    id_matricula: str
    id_usuario: str
    id_curso: str
    fecha: str


# Esquemas de miembros

class MiembroProyectoCreate(BaseModel):
    """Esquema de entrada para asignar un miembro a un proyecto."""
    id_usuario: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Identificador del usuario a asignar.",
    )
    rol: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Rol del usuario dentro del proyecto.",
    )

    model_config = {"extra": "forbid"}

    @field_validator("id_usuario")
    @classmethod
    def id_usuario_valido(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El id_usuario no puede estar vacío o ser solo espacios.")
        return v.strip()

    @field_validator("rol")
    @classmethod
    def rol_valido(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El rol no puede estar vacío.")
        if v not in ROLES_PERMITIDOS:
            raise ValueError(
                f"Rol '{v}' no permitido. Roles válidos: {ROLES_PERMITIDOS}"
            )
        return v


class MiembroProyectoResponse(BaseModel):
    """Esquema de salida para representar la pertenencia a un proyecto."""
    id_miembro: str
    id_proyecto: str
    id_usuario: str
    rol: str


# Esquemas de permisos

class VerificarPermisoRequest(BaseModel):
    """Esquema de entrada para verificar si un usuario tiene un rol."""
    rol: str = Field(
        ...,
        min_length=1,
        description="El rol o permiso a verificar.",
    )

    model_config = {"extra": "forbid"}


class VerificarPermisoResponse(BaseModel):
    """Esquema de salida para el resultado de verificación de permiso."""
    id_proyecto: str
    id_usuario: str
    rol_solicitado: str
    tiene_permiso: bool


class TareaCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id_usuario: str = Field(min_length=1, max_length=50)
    titulo: str = Field(min_length=1, max_length=150)
    descripcion: str = Field(default="", max_length=500)
    hito: str = Field(default="", max_length=80)
    fecha_limite: date


class TareaResponse(TareaCreate):
    id_tarea: str
    id_proyecto: str
    estado: str
    vencida: bool
    motivo_rechazo: str | None = None


class TareaCambioEstado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accion: Literal["iniciar", "enviar_revision", "aprobar", "rechazar"]
    motivo_rechazo: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validar_motivo_rechazo(self) -> "TareaCambioEstado":
        if self.accion == "rechazar":
            self.motivo_rechazo = (self.motivo_rechazo or "").strip()
            if not self.motivo_rechazo:
                raise ValueError("Escribe el motivo del rechazo.")
        elif self.motivo_rechazo is not None:
            raise ValueError("El motivo solo corresponde a un rechazo.")
        return self
