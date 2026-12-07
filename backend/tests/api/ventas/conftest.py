import pytest
from rest_framework.test import APIClient


def _cliente(usuario):
    cliente = APIClient()
    cliente.force_authenticate(usuario)
    return cliente


@pytest.fixture
def cliente_administrador(usuario_administrador):
    return _cliente(usuario_administrador)


@pytest.fixture
def cliente_vendedor(usuario_vendedor):
    return _cliente(usuario_vendedor)


@pytest.fixture
def cliente_almacenista(usuario_almacenista):
    return _cliente(usuario_almacenista)
