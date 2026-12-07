from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone

from comun.models import Configuracion
from inventario.services import registrar_ajuste
from usuarios.roles import ADMINISTRADOR, ALMACENISTA, VENDEDOR
from ventas.models import MetodoPago, TasaCambio


def crear_usuario(username, rol=None, superusuario=False):
    Usuario = get_user_model()
    usuario = Usuario.objects.create_user(
        username=username,
        password="clave-segura-123",
        is_superuser=superusuario,
        is_staff=superusuario,
    )
    if rol is not None:
        grupo, _ = Group.objects.get_or_create(name=rol)
        usuario.groups.add(grupo)
    return usuario


@pytest.fixture
def usuario_administrador(db):
    return crear_usuario("admin", rol=ADMINISTRADOR)


@pytest.fixture
def otro_administrador(db):
    return crear_usuario("admin-2", rol=ADMINISTRADOR)


@pytest.fixture
def usuario_vendedor(db):
    return crear_usuario("vendedor", rol=VENDEDOR)


@pytest.fixture
def usuario_almacenista(db):
    return crear_usuario("almacenista", rol=ALMACENISTA)


@pytest.fixture
def usuario_sin_rol(db):
    return crear_usuario("sin-rol")


@pytest.fixture
def superusuario(db):
    return crear_usuario("superusuario", superusuario=True)


@pytest.fixture
def metodo_pago(usuario_administrador):
    return MetodoPago.objects.create(
        nombre="Efectivo USD",
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )


@pytest.fixture
def tasa_cambio(usuario_administrador):
    return TasaCambio.objects.create(
        fecha=timezone.localdate(),
        valor=Decimal("36.500000"),
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )


@pytest.fixture
def configuracion(usuario_administrador):
    return Configuracion.objects.create(
        descuento_maximo_vendedor=Decimal("5.00"),
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )


@pytest.fixture
def dar_stock(usuario_administrador):
    def _dar(presentacion, cantidad=Decimal("10.000")):
        return registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_positivo",
            cantidad=cantidad,
            motivo="Inventario inicial de prueba",
            usuario=usuario_administrador,
        )

    return _dar


@pytest.fixture
def stock_inicial(dar_stock, presentacion):
    dar_stock(presentacion)
    return presentacion


@pytest.fixture
def segunda_presentacion(crear_presentacion, producto, otro_formato):
    return crear_presentacion(
        producto,
        otro_formato,
        sku="SKU-002",
        precio_venta=Decimal("5.00"),
    )
