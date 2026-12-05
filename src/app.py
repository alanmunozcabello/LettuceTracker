"""Punto de entrada de la aplicación FastAPI."""

from __future__ import annotations

from fastapi import Cookie, FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.route.administracion_routes import router as administracion_router
from src.route.autenticacion_routes import (
    _respuesta_pagina_protegida,
    router as autenticacion_router,
)
from src.route.feedback_routes import router as feedback_router
from src.services.autenticacion import JWT_COOKIE_NAME
from src.services.persistencia_sqlite import inicializar_datos_semilla

app = FastAPI(
    title="LettuceTracker API",
    description=(
        "API del sistema LettuceTracker — Gestión Documental de Proyectos. "
        "Universidad de Talca, Departamento de Ciencias de la Computación."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(administracion_router)
app.include_router(autenticacion_router)
app.include_router(feedback_router)


@app.middleware("http")
async def no_cache_api_responses(request, call_next):
    """Evita que el navegador almacene respuestas que contienen datos de sesión."""
    response = await call_next(request)
    if request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


@app.get("/static/html/dashboard.html", include_in_schema=False)
def dashboard_estatico_protegido(
    token: str | None = Cookie(default=None, alias=JWT_COOKIE_NAME),
) -> Response:
    """Evita el acceso directo al HTML del dashboard sin autenticación."""
    return _respuesta_pagina_protegida("src/static/html/dashboard.html", token)


@app.get("/static/html/feedback.html", include_in_schema=False)
def feedback_estatico_protegido(
    token: str | None = Cookie(default=None, alias=JWT_COOKIE_NAME),
) -> Response:
    """Sirve la encuesta solo a usuarios autenticados."""
    return _respuesta_pagina_protegida("src/static/html/feedback.html", token)


@app.get("/static/html/matriculas.html", include_in_schema=False)
def matriculas_estatico_protegido(
    token: str | None = Cookie(default=None, alias=JWT_COOKIE_NAME),
) -> Response:
    """Sirve la pantalla de matrículas solo a usuarios autenticados."""
    return _respuesta_pagina_protegida("src/static/html/matriculas.html", token)


app.mount("/static", StaticFiles(directory="src/static"), name="static")


@app.get("/")
def root():
    """Endpoint raíz."""
    return {"message": "Bienvenido a LettuceTracker API"}

@app.on_event("startup")
def startup_event():
    """Inicializa los datos semilla."""
    inicializar_datos_semilla()

@app.get("/health", tags=["Sistema"])
def health_check():
    """Endpoint de salud."""
    return {"status": "ok", "servicio": "LettuceTracker API", "version": "0.1.0"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.app:app", host="0.0.0.0", port=8000, reload=True)

#Por si falla vs code: 
#   cd LettuceTracker
#   python -m uvicorn src.app:app --reload