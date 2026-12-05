"""Pruebas del envío autenticado de encuestas de feedback."""

from __future__ import annotations

import json
from unittest import mock

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path):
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
        from src.services.autenticacion import JWT_COOKIE_NAME, crear_token_acceso

        with TestClient(app) as test_client:
            test_client.cookies.set(
                JWT_COOKIE_NAME,
                crear_token_acceso({"id": "USR001", "email": "nurbina@alumnos.utalca.cl"}),
            )
            yield test_client


def test_pagina_feedback_requiere_autenticacion(client):
    client.cookies.clear()

    response = client.get("/static/html/feedback.html", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/static/html/login.html"


def test_envio_feedback_requiere_autenticacion(client):
    client.cookies.clear()

    response = client.post(
        "/api/v1/feedback",
        json={"satisfaccion": 4, "facilidad": 4, "recomendacion": 8},
    )

    assert response.status_code == 401


def test_feedback_se_guarda_en_sqlite_asociado_al_usuario(client, tmp_path):
    response = client.post(
        "/api/v1/feedback",
        json={
            "satisfaccion": 5,
            "facilidad": 4,
            "recomendacion": 9,
            "area": "proyectos",
            "comentario": "  Buen trabajo  ",
        },
    )

    assert response.status_code == 201
    assert response.json()["id_feedback"].startswith("FDB-")

    from src.services.persistencia_sqlite import buscar_registros

    with mock.patch("src.services.persistencia_sqlite._DATA_DIR", tmp_path):
        registros = buscar_registros("feedback")

    assert len(registros) == 1
    assert registros[0]["id_usuario"] == "USR001"
    assert registros[0]["comentario"] == "Buen trabajo"


@pytest.mark.parametrize(
    "datos",
    [
        {"satisfaccion": 0, "facilidad": 4, "recomendacion": 9},
        {"satisfaccion": 4, "facilidad": 6, "recomendacion": 9},
        {"satisfaccion": 4, "facilidad": 4, "recomendacion": 11},
        {"satisfaccion": 4, "facilidad": 4, "recomendacion": 9, "area": "inventada"},
    ],
)
def test_feedback_rechaza_respuestas_fuera_de_rango(client, datos):
    response = client.post("/api/v1/feedback", json=datos)

    assert response.status_code == 422
