"""Pruebas del login provisional contra usuarios almacenados en SQLite."""

from __future__ import annotations

import json
from unittest import mock

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path):
    """Cliente con una colección de usuarios aislada."""
    usuarios = [
        {
            "id": "USR001",
            "nombre": "Nicolas Urbina",
            "email": "nurbina@alumnos.utalca.cl",
            "contrasena": "nurbina123",
        }
    ]
    (tmp_path / "usuarios.json").write_text(json.dumps(usuarios), encoding="utf-8")

    with mock.patch("src.services.persistencia_sqlite._DATA_DIR", tmp_path):
        from src.app import app

        with TestClient(app) as client:
            yield client


def test_login_exitoso(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "NURBINA@ALUMNOS.UTALCA.CL", "contrasena": "nurbina123"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "autenticado": True,
        "usuario": {
            "id": "USR001",
            "nombre": "Nicolas Urbina",
            "email": "nurbina@alumnos.utalca.cl",
        },
    }


@pytest.mark.parametrize(
    "credenciales",
    [
        {"email": "nurbina@alumnos.utalca.cl", "contrasena": "incorrecta"},
        {"email": "otro@alumnos.utalca.cl", "contrasena": "nurbina123"},
    ],
)
def test_login_rechaza_credenciales_invalidas(client, credenciales):
    response = client.post("/api/v1/auth/login", json=credenciales)

    assert response.status_code == 401
    assert response.json()["detail"] == "Correo o contraseña incorrectos."


def test_login_rechaza_campos_extra(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "nurbina@alumnos.utalca.cl",
            "contrasena": "nurbina123",
            "rol": "admin",
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "ruta",
    [
        "/static/html/dashboard.html",
        "/static/html/feedback.html",
        "/static/html/matriculas.html",
        "/api/v1/auth/dashboard",
    ],
)
def test_paginas_protegidas_redirigen_al_login_sin_sesion(client, ruta):
    response = client.get(ruta, follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/static/html/login.html"
    assert "no-store" in response.headers["cache-control"]


def test_api_de_sesion_sigue_respondiendo_401_sin_sesion(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_logout_impide_reutilizar_la_sesion_en_el_navegador(client):
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "nurbina@alumnos.utalca.cl", "contrasena": "nurbina123"},
    )
    assert login_response.status_code == 200
    token_anterior = login_response.cookies["lettuce_access_token"]
    assert client.get("/static/html/dashboard.html").status_code == 200

    logout_response = client.post("/api/v1/auth/logout")

    assert logout_response.status_code == 204
    client.cookies.set("lettuce_access_token", token_anterior)
    assert client.get("/api/v1/auth/me").status_code == 401
    for ruta in (
        "/static/html/dashboard.html",
        "/static/html/matriculas.html",
    ):
        response = client.get(ruta, follow_redirects=False)
        assert response.status_code == 303
        assert response.headers["location"] == "/static/html/login.html"


def test_interfaz_autenticada_y_api_indican_no_cache(client):
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "nurbina@alumnos.utalca.cl", "contrasena": "nurbina123"},
    )
    assert login_response.status_code == 200

    pagina = client.get("/static/html/matriculas.html")
    sesion = client.get("/api/v1/auth/me")

    assert pagina.status_code == 200
    assert "no-store" in pagina.headers["cache-control"]
    assert sesion.status_code == 200
    assert "no-store" in sesion.headers["cache-control"]
