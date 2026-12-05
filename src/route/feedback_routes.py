"""Rutas HTTP del módulo de encuestas de retroalimentación."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Cookie, status

from src.models.schemas import FeedbackCreate, FeedbackResponse
from src.route.autenticacion_routes import _usuario_de_token
from src.services.autenticacion import JWT_COOKIE_NAME
from src.services.persistencia_sqlite import agregar_registro

router = APIRouter(prefix="/api/v1/feedback", tags=["Feedback"])


@router.post(
    "",
    response_model=FeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Enviar encuesta de feedback",
)
def enviar_feedback(
    datos: FeedbackCreate,
    token: str | None = Cookie(default=None, alias=JWT_COOKIE_NAME),
) -> FeedbackResponse:
    """Guarda la opinión asociada al usuario autenticado."""
    usuario = _usuario_de_token(token)
    respuesta = {
        "id_feedback": f"FDB-{uuid.uuid4().hex[:12].upper()}",
        "id_usuario": str(usuario["id"]),
        **datos.model_dump(),
        "fecha": datetime.now(timezone.utc).isoformat(),
    }
    agregar_registro("feedback", respuesta)
    return FeedbackResponse(id_feedback=respuesta["id_feedback"], fecha=respuesta["fecha"])
