"""Modelo de tareas y transiciones del patron State."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from src.services.excepciones import ReglaNegocioError


class EstadoTarea:
    nombre: str

    def iniciar(self, contexto: Tarea) -> None:
        self._rechazar_transicion("iniciar")

    def enviar_revision(self, contexto: Tarea) -> None:
        self._rechazar_transicion("enviar a revision")

    def aprobar(self, contexto: Tarea) -> None:
        self._rechazar_transicion("aprobar")

    def rechazar(self, contexto: Tarea) -> None:
        self._rechazar_transicion("rechazar")

    def get_nombre(self) -> str:
        return self.nombre

    def _rechazar_transicion(self, accion: str) -> None:
        raise ReglaNegocioError(f"No se puede {accion} una tarea en estado {self.nombre}.")


class EstadoPendiente(EstadoTarea):
    nombre = "Pendiente"

    def iniciar(self, contexto: Tarea) -> None:
        contexto.set_estado(EstadoEnProgreso())


class EstadoEnProgreso(EstadoTarea):
    nombre = "En progreso"

    def enviar_revision(self, contexto: Tarea) -> None:
        contexto.set_estado(EstadoEnRevision())


class EstadoEnRevision(EstadoTarea):
    nombre = "En revisión"

    def aprobar(self, contexto: Tarea) -> None:
        contexto.set_estado(EstadoFinalizada())

    def rechazar(self, contexto: Tarea) -> None:
        contexto.set_estado(EstadoEnProgreso())


class EstadoFinalizada(EstadoTarea):
    nombre = "Finalizada"


_ESTADOS = {
    estado.nombre: estado
    for estado in (EstadoPendiente, EstadoEnProgreso, EstadoEnRevision, EstadoFinalizada)
}


@dataclass
class Tarea:
    id_tarea: str
    id_proyecto: str
    id_usuario: str
    titulo: str
    fecha_limite: date
    descripcion: str = ""
    hito: str = ""
    motivo_rechazo: str | None = None
    estado_actual: EstadoTarea = field(default_factory=EstadoPendiente)

    def set_estado(self, estado: EstadoTarea) -> None:
        self.estado_actual = estado

    def iniciar(self) -> None:
        self.estado_actual.iniciar(self)

    def enviar_revision(self) -> None:
        self.estado_actual.enviar_revision(self)

    def aprobar(self) -> None:
        self.estado_actual.aprobar(self)

    def rechazar(self) -> None:
        self.estado_actual.rechazar(self)

    def to_dict(self) -> dict[str, str | None]:
        return {
            "id_tarea": self.id_tarea,
            "id_proyecto": self.id_proyecto,
            "id_usuario": self.id_usuario,
            "titulo": self.titulo,
            "descripcion": self.descripcion,
            "hito": self.hito,
            "motivo_rechazo": self.motivo_rechazo,
            "fecha_limite": self.fecha_limite.isoformat(),
            "estado": self.estado_actual.get_nombre(),
        }

    @classmethod
    def from_dict(cls, datos: dict) -> Tarea:
        campos = dict(datos)
        estado = _ESTADOS[campos.pop("estado")]()
        campos["fecha_limite"] = date.fromisoformat(campos["fecha_limite"])
        return cls(**campos, estado_actual=estado)
