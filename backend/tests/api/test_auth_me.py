import pytest
from django.urls import reverse
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_me_exige_autenticacion():
    respuesta = APIClient().get(reverse("auth_me"))

    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["codigo"] == "no_autenticado"


@pytest.mark.django_db
def test_me_devuelve_datos_y_roles(usuario_vendedor):
    usuario_vendedor.first_name = "Ana"
    usuario_vendedor.last_name = "Pérez"
    usuario_vendedor.email = "ana@colormax.test"
    usuario_vendedor.save()

    cliente = APIClient()
    cliente.force_authenticate(usuario_vendedor)
    respuesta = cliente.get(reverse("auth_me"))

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": usuario_vendedor.id,
        "username": "vendedor-api",
        "nombre": "Ana Pérez",
        "email": "ana@colormax.test",
        "is_active": True,
        "is_superuser": False,
        "roles": ["Vendedor"],
    }


@pytest.mark.django_db
@pytest.mark.parametrize(
    "fixture_usuario",
    ["usuario_administrador", "usuario_vendedor", "usuario_almacenista", "usuario_sin_rol"],
)
def test_me_esta_disponible_para_cualquier_usuario_autenticado(fixture_usuario, request):
    usuario = request.getfixturevalue(fixture_usuario)

    cliente = APIClient()
    cliente.force_authenticate(usuario)
    respuesta = cliente.get(reverse("auth_me"))

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == usuario.id


@pytest.mark.django_db
def test_me_superusuario_sin_grupo(superusuario):
    cliente = APIClient()
    cliente.force_authenticate(superusuario)

    respuesta = cliente.get(reverse("auth_me"))

    assert respuesta.status_code == 200
    assert respuesta.json()["is_superuser"] is True
    assert respuesta.json()["roles"] == []
