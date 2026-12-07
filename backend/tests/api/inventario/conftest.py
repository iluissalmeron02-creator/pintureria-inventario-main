import pytest
from rest_framework.test import APIClient


@pytest.fixture
def cliente_administrador(usuario_administrador):
    cliente = APIClient()
    cliente.force_authenticate(usuario_administrador)
    return cliente


@pytest.fixture
def cliente_almacenista(usuario_almacenista):
    cliente = APIClient()
    cliente.force_authenticate(usuario_almacenista)
    return cliente


@pytest.fixture
def cliente_vendedor(usuario_vendedor):
    cliente = APIClient()
    cliente.force_authenticate(usuario_vendedor)
    return cliente


@pytest.fixture
def cliente_sin_rol(usuario_sin_rol):
    cliente = APIClient()
    cliente.force_authenticate(usuario_sin_rol)
    return cliente
