from datetime import timedelta

import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken


def iniciar_sesion(cliente, username="vendedor-api"):
    return cliente.post(
        reverse("token_obtain_pair"),
        {"username": username, "password": "clave-segura-123"},
        format="json",
    )


@pytest.mark.django_db
def test_logout_revoca_el_refresh_token(usuario_vendedor):
    cliente = APIClient()
    login = iniciar_sesion(cliente)
    access = login.json()["access"]
    refresh = login.json()["refresh"]
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    respuesta = cliente.post(
        reverse("auth_logout"),
        {"refresh": refresh},
        format="json",
    )

    assert respuesta.status_code == 204

    reutilizado = APIClient().post(
        reverse("token_refresh"),
        {"refresh": refresh},
        format="json",
    )

    assert reutilizado.status_code == 401
    assert reutilizado.json()["error"]["codigo"] == "token_invalido"


@pytest.mark.django_db
def test_logout_es_idempotente_con_el_mismo_token(usuario_vendedor):
    cliente = APIClient()
    login = iniciar_sesion(cliente)
    access = login.json()["access"]
    refresh = login.json()["refresh"]
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    primera = cliente.post(reverse("auth_logout"), {"refresh": refresh}, format="json")
    segunda = cliente.post(reverse("auth_logout"), {"refresh": refresh}, format="json")

    assert primera.status_code == 204
    assert segunda.status_code == 204


@pytest.mark.django_db
def test_logout_con_token_invalido_responde_204(usuario_vendedor):
    cliente = APIClient()
    cliente.force_authenticate(usuario_vendedor)

    respuesta = cliente.post(
        reverse("auth_logout"),
        {"refresh": "esto-no-es-un-token"},
        format="json",
    )

    assert respuesta.status_code == 204


@pytest.mark.django_db
def test_logout_con_token_expirado_responde_204(usuario_vendedor):
    token = RefreshToken.for_user(usuario_vendedor)
    token.set_exp(lifetime=timedelta(seconds=-1))

    cliente = APIClient()
    cliente.force_authenticate(usuario_vendedor)

    respuesta = cliente.post(
        reverse("auth_logout"),
        {"refresh": str(token)},
        format="json",
    )

    assert respuesta.status_code == 204


@pytest.mark.django_db
def test_logout_sin_refresh_responde_204(usuario_vendedor):
    cliente = APIClient()
    cliente.force_authenticate(usuario_vendedor)

    respuesta = cliente.post(reverse("auth_logout"), {}, format="json")

    assert respuesta.status_code == 204


@pytest.mark.django_db
def test_logout_exige_autenticacion():
    respuesta = APIClient().post(
        reverse("auth_logout"),
        {"refresh": "cualquier-token"},
        format="json",
    )

    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["codigo"] == "no_autenticado"
