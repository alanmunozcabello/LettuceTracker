"""Rutas HTTP del login provisional."""

from __future__ import annotations

from fastapi import APIRouter, Cookie, HTTPException, Response, status
from fastapi.responses import FileResponse, RedirectResponse

from src.models.schemas import LoginRequest, LoginResponse, SesionResponse
from src.services.autenticacion import (
    JWT_COOKIE_NAME,
    JWT_COOKIE_SECURE,
    JWT_EXPIRATION_HOURS,
    CredencialesInvalidas,
    autenticar_usuario,
    crear_token_acceso,
    validar_token_acceso,
)
from src.services.persistencia_sqlite import buscar_registro, revocar_token

router = APIRouter(prefix="/api/v1/auth", tags=["Autenticación"])

_HEADERS_PAGINA_PROTEGIDA = {
    "Cache-Control": "no-store, no-cache, must-revalidate, private",
    "Pragma": "no-cache",
    "Expires": "0",
}


@router.post("/login", response_model=LoginResponse, summary="Iniciar sesión")
def iniciar_sesion(datos: LoginRequest) -> Response:
    """Valida correo y contraseña contra los usuarios registrados en SQLite."""
    try:
        usuario = autenticar_usuario(datos.email, datos.contrasena)
    except CredencialesInvalidas:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos.",
        )

    token = crear_token_acceso(usuario)
    response = Response(
        content=LoginResponse(autenticado=True, usuario=usuario).model_dump_json(),
        media_type="application/json",
        headers={"Cache-Control": "no-store"},
    )
    response.set_cookie(
        key=JWT_COOKIE_NAME,
        value=token,
        max_age=JWT_EXPIRATION_HOURS * 60 * 60,
        httponly=True,
        secure=JWT_COOKIE_SECURE,
        samesite="lax",
        path="/",
    )
    return response


def _usuario_de_token(token: str | None) -> dict[str, str | None]:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La sesión no está autenticada.",
        )
    try:
        claims = validar_token_acceso(token)
    except CredencialesInvalidas:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La sesión expiró o no es válida.",
        )

    usuario = buscar_registro("usuarios", "id", str(claims.get("sub")))
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El usuario de la sesión ya no existe.",
        )
    return {
        "id": usuario.get("id"),
        "nombre": usuario.get("nombre"),
        "email": usuario.get("email"),
    }


def _respuesta_pagina_protegida(ruta: str, token: str | None) -> Response:
    try:
        _usuario_de_token(token)
    except HTTPException as error:
        if error.status_code != status.HTTP_401_UNAUTHORIZED:
            raise
        return RedirectResponse(
            "/static/html/login.html",
            status_code=status.HTTP_303_SEE_OTHER,
            headers=_HEADERS_PAGINA_PROTEGIDA,
        )

    return FileResponse(ruta, headers=_HEADERS_PAGINA_PROTEGIDA)


@router.get("/me", response_model=SesionResponse, summary="Validar sesión")
def validar_sesion(
    token: str | None = Cookie(default=None, alias=JWT_COOKIE_NAME),
) -> SesionResponse:
    """Comprueba que la cookie JWT siga vigente."""
    return SesionResponse(autenticado=True, usuario=_usuario_de_token(token))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Cerrar sesión")
def cerrar_sesion(
    response: Response,
    token: str | None = Cookie(default=None, alias=JWT_COOKIE_NAME),
) -> Response:
    """Revoca la sesión activa y elimina su cookie del navegador."""
    if token:
        try:
            claims = validar_token_acceso(token)
        except CredencialesInvalidas:
            pass
        else:
            revocar_token(str(claims["jti"]), int(claims["exp"]))
    response.delete_cookie(
        key=JWT_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=JWT_COOKIE_SECURE,
        samesite="lax",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/dashboard", include_in_schema=False)
def dashboard_protegido(
    token: str | None = Cookie(default=None, alias=JWT_COOKIE_NAME),
) -> Response:
    """Sirve el dashboard solo a sesiones con un JWT válido."""
    return _respuesta_pagina_protegida("src/static/html/dashboard.html", token)
