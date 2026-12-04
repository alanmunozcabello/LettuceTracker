"""AdministracionFacade — Punto de entrada único de la capa de rutas al módulo MD0008."""

from __future__ import annotations

from datetime import date

from src.models.matricula import Matricula
from src.models.miembro_proyecto import MiembroProyecto
from src.models.proyecto import Proyecto
from src.models.tarea import Tarea
from src.services.gestor_matricula import GestorMatricula
from src.services.gestor_permiso import GestorPermiso
from src.services.gestor_proyectos import GestorProyectos
from src.services.gestor_tareas import GestorTareas


class AdministracionFacade:
    """Fachada que orquesta los gestores del módulo MD0008."""

    def __init__(self) -> None:
        self._gestor_proyectos = GestorProyectos()
        self._gestor_matricula = GestorMatricula()
        self._gestor_permiso = GestorPermiso()
        self._gestor_tareas = GestorTareas(self._gestor_permiso, self._gestor_proyectos)

    def asignar_tarea(
        self, id_proyecto: str, id_usuario: str, titulo: str, fecha_limite: date,
        descripcion: str = "", hito: str = "",
    ) -> Tarea:
        return self._gestor_tareas.asignar_tarea(
            id_proyecto, id_usuario, titulo, fecha_limite, descripcion, hito,
        )

    def listar_tareas(self, id_proyecto: str) -> list[Tarea]:
        return self._gestor_tareas.listar_tareas(id_proyecto)

    def cambiar_estado_tarea(
        self, id_proyecto: str, id_tarea: str, accion: str, motivo_rechazo: str | None = None,
    ) -> Tarea:
        return self._gestor_tareas.cambiar_estado(id_proyecto, id_tarea, accion, motivo_rechazo)

    def crear_proyecto(self, id: str, nombre: str, descripcion: str) -> Proyecto:
        """Crea un proyecto delegando en GestorProyectos."""
        return self._gestor_proyectos.registrar_proyecto(id, nombre, descripcion)

    def consultar_proyecto(self, id_proyecto: str) -> Proyecto:
        """Consulta un proyecto por su identificador."""
        return self._gestor_proyectos.buscar_proyecto(id_proyecto)

    def matricular_estudiante(self, id_usuario: str, id_curso: str) -> Matricula:
        """Registra la matrícula de un estudiante en un curso."""
        return self._gestor_matricula.registrar_matricula(id_usuario, id_curso)

    def asignar_permiso(self, id_proyecto: str, id_usuario: str, rol: str) -> tuple[MiembroProyecto, bool]:
        """Asigna un rol a un usuario en un proyecto. Devuelve (miembro, es_nuevo)."""
        return self._gestor_permiso.asignar_rol(id_proyecto, id_usuario, rol)

    def consultar_miembro(self, id_proyecto: str, id_usuario: str) -> MiembroProyecto:
        """Consulta la pertenencia de un usuario a un proyecto."""
        return self._gestor_permiso.buscar_miembro(id_proyecto, id_usuario)

    def listar_proyectos(self) -> list[Proyecto]:
        """Lista los proyectos delegando en GestorProyectos."""
        return self._gestor_proyectos.listar_proyectos()

    def consultar_matricula(self, id_matricula: str) -> Matricula:
        """Consulta una matrícula delegando en GestorMatricula."""
        return self._gestor_matricula.buscar_matricula(id_matricula)

    def listar_matriculas(self, id_usuario: str | None = None, id_curso: str | None = None) -> list[Matricula]:
        """Lista matrículas con filtros opcionales."""
        return self._gestor_matricula.listar_matriculas(id_usuario, id_curso)

    def listar_miembros(self, id_proyecto: str) -> list[MiembroProyecto]:
        """Lista los miembros de un proyecto."""
        return self._gestor_permiso.listar_miembros(id_proyecto)

    def verificar_permiso(self, id_proyecto: str, id_usuario: str, rol: str) -> bool:
        """Verifica un rol delegando en GestorPermiso."""
        return self._gestor_permiso.verificar_permiso(id_proyecto, id_usuario, rol)
