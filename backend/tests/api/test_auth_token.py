import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from tests.api.helpers import crear_usuario


@pytest.mark.django_db
def test_login_con_credenciales_validas():
    crear_usuario("login-ok")

    respuesta = APIClient().post(
        reverse("token_obtain_pair"),
        {"username": "login-ok", "password": "clave-segura-123"},
        format="json",
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["access"]
    assert respuesta.json()["refresh"]


@pytest.mark.django_db
def test_login_con_credenciales_invalidas():
    crear_usuario("login-malo")

    respuesta = APIClient().post(
        reverse("token_obtain_pair"),
        {"username": "login-malo", "password": "incorrecta"},
        format="json",
    )

    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["codigo"] == "credenciales_invalidas"
    assert respuesta.json()["error"]["mensaje"] == "Usuario o contraseña incorrectos."


@pytest.mark.django_db
def test_refresh_rota_el_token_y_bloquea_el_anterior():
    crear_usuario("refresh-ok")
    cliente = APIClient()
    login = cliente.post(
        reverse("token_obtain_pair"),
        {"username": "refresh-ok", "password": "clave-segura-123"},
        format="json",
    )
    refresh_original = login.json()["refresh"]

    rotado = cliente.post(
        reverse("token_refresh"),
        {"refresh": refresh_original},
        format="json",
    )

    assert rotado.status_code == 200
    assert rotado.json()["access"]
    assert rotado.json()["refresh"] != refresh_original

    reutilizado = cliente.post(
        reverse("token_refresh"),
        {"refresh": refresh_original},
        format="json",
    )

    assert reutilizado.status_code == 401
    assert reutilizado.json()["error"]["codigo"] == "token_invalido"
