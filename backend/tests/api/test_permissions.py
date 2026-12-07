from types import SimpleNamespace

import pytest
from django.contrib.auth.models import AnonymousUser

from usuarios.permissions import EsAdministrador, EsAdministradorOAlmacenista, PuedeVender


def peticion(usuario):
    return SimpleNamespace(user=usuario)


@pytest.mark.django_db
def test_es_administrador(
    usuario_administrador, usuario_vendedor, usuario_almacenista, superusuario
):
    permiso = EsAdministrador()

    assert permiso.has_permission(peticion(usuario_administrador), None) is True
    assert permiso.has_permission(peticion(superusuario), None) is True
    assert permiso.has_permission(peticion(usuario_vendedor), None) is False
    assert permiso.has_permission(peticion(usuario_almacenista), None) is False
    assert permiso.has_permission(peticion(AnonymousUser()), None) is False


@pytest.mark.django_db
def test_es_administrador_o_almacenista(
    usuario_administrador,
    usuario_vendedor,
    usuario_almacenista,
    usuario_sin_rol,
    superusuario,
):
    permiso = EsAdministradorOAlmacenista()

    assert permiso.has_permission(peticion(usuario_administrador), None) is True
    assert permiso.has_permission(peticion(usuario_almacenista), None) is True
    assert permiso.has_permission(peticion(superusuario), None) is True
    assert permiso.has_permission(peticion(usuario_vendedor), None) is False
    assert permiso.has_permission(peticion(usuario_sin_rol), None) is False


@pytest.mark.django_db
def test_puede_vender(
    usuario_administrador,
    usuario_vendedor,
    usuario_almacenista,
    usuario_sin_rol,
    superusuario,
):
    permiso = PuedeVender()

    assert permiso.has_permission(peticion(usuario_administrador), None) is True
    assert permiso.has_permission(peticion(usuario_vendedor), None) is True
    assert permiso.has_permission(peticion(superusuario), None) is True
    assert permiso.has_permission(peticion(usuario_almacenista), None) is False
    assert permiso.has_permission(peticion(usuario_sin_rol), None) is False
