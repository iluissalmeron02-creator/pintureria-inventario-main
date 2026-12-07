import pytest

from tests.api.helpers import crear_usuario
from usuarios.roles import ADMINISTRADOR, ALMACENISTA, VENDEDOR


@pytest.fixture
def usuario_administrador(db):
    return crear_usuario("admin-api", rol=ADMINISTRADOR)


@pytest.fixture
def usuario_vendedor(db):
    return crear_usuario("vendedor-api", rol=VENDEDOR)


@pytest.fixture
def usuario_almacenista(db):
    return crear_usuario("almacenista-api", rol=ALMACENISTA)


@pytest.fixture
def usuario_sin_rol(db):
    return crear_usuario("sin-rol-api")


@pytest.fixture
def superusuario(db):
    return crear_usuario("superusuario-api", superusuario=True)
