from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from catalogo.models import (
    Acabado,
    Categoria,
    Color,
    FormatoPresentacion,
    Marca,
    Presentacion,
    Producto,
    UnidadMedida,
)


@pytest.fixture
def usuario(db):
    return get_user_model().objects.create_user(
        username="tester",
        password="clave-segura-123",
    )


@pytest.fixture
def categoria(usuario):
    return Categoria.objects.create(
        nombre="Esmaltes",
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def marca(usuario):
    return Marca.objects.create(
        nombre="Pinturas Andinas",
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def unidad(usuario):
    return UnidadMedida.objects.create(
        nombre="Galón",
        abreviatura="gal",
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def color(usuario):
    return Color.objects.create(
        nombre="Blanco",
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def acabado(usuario):
    return Acabado.objects.create(
        nombre="Mate",
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def formato(usuario, unidad):
    return FormatoPresentacion.objects.create(
        nombre="Galón",
        unidad_medida=unidad,
        contenido=Decimal("1.000"),
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def otro_formato(usuario, unidad):
    return FormatoPresentacion.objects.create(
        nombre="Cuarto",
        unidad_medida=unidad,
        contenido=Decimal("0.250"),
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def producto(usuario, categoria, marca):
    return Producto.objects.create(
        nombre="Esmalte Sintético",
        categoria=categoria,
        marca=marca,
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def crear_presentacion(usuario):
    def _crear(producto, formato, **datos):
        valores = {
            "sku": "SKU-001",
            "precio_venta": Decimal("10.00"),
        }
        valores.update(datos)
        return Presentacion.objects.create(
            producto=producto,
            formato_presentacion=formato,
            creado_por=usuario,
            actualizado_por=usuario,
            **valores,
        )

    return _crear


@pytest.fixture
def presentacion(crear_presentacion, producto, formato):
    return crear_presentacion(producto, formato)
