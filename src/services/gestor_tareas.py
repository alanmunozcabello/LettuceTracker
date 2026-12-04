"""Asignacion y seguimiento de tareas por proyecto."""

from datetime import date
from uuid import uuid4

from src.models.tarea import Tarea
from src.services.excepciones import EntidadNoEncontrada, ReglaNegocioError
from src.services.gestor_permiso import GestorPermiso
from src.services.gestor_proyectos import GestorProyectos
from src.services.persistencia_sqlite import (
    actualizar_estado_tarea,
    agregar_registro,
    buscar_registros,
)


class GestorTareas:
    def __init__(self, permisos: GestorPermiso, proyectos: GestorProyectos) -> None:
        self._permisos = permisos
        self._proyectos = proyectos

    def asignar_tarea(
        self, id_proyecto: str, id_usuario: str, titulo: str, fecha_limite: date,
        descripcion: str = "", hito: str = "",
    ) -> Tarea:
        self._permisos.buscar_miembro(id_proyecto, id_usuario)
        tarea = Tarea(
            id_tarea=f"TAR-{uuid4().hex.upper()}", id_proyecto=id_proyecto,
            id_usuario=id_usuario, titulo=titulo, fecha_limite=fecha_limite,
            descripcion=descripcion, hito=hito,
        )
        agregar_registro("tareas", tarea.to_dict())
        return tarea

    def listar_tareas(self, id_proyecto: str) -> list[Tarea]:
        self._proyectos.buscar_proyecto(id_proyecto)
        return [
            Tarea.from_dict(registro)
            for registro in buscar_registros("tareas", {"id_proyecto": id_proyecto})
        ]

    def cambiar_estado(
        self, id_proyecto: str, id_tarea: str, accion: str, motivo_rechazo: str | None = None,
    ) -> Tarea:
        registros = buscar_registros("tareas", {"id_proyecto": id_proyecto, "id_tarea": id_tarea})
        if not registros:
            raise EntidadNoEncontrada("Tarea", id_tarea)

        tarea = Tarea.from_dict(registros[0])
        anterior = tarea.estado_actual.get_nombre()
        acciones = {
            "iniciar": tarea.iniciar,
            "enviar_revision": tarea.enviar_revision,
            "aprobar": tarea.aprobar,
            "rechazar": tarea.rechazar,
        }
        acciones[accion]()
        if not actualizar_estado_tarea(id_tarea, anterior, tarea.estado_actual.get_nombre(), motivo_rechazo):
            raise ReglaNegocioError("El estado cambio. Actualiza la lista e intenta de nuevo.")
        if motivo_rechazo is not None:
            tarea.motivo_rechazo = motivo_rechazo
        return tarea
