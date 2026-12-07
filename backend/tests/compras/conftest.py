from datetime import date
from decimal import Decimal

import pytest

from compras.models import Compra, DetalleCompra, Proveedor


@pytest.fixture
def proveedor(usuario):
    return Proveedor.objects.create(
        nombre="Pinturas Andinas",
        rif="J-12345678-9",
        contacto_nombre="Ana Pérez",
        telefono="0414-1234567",
        email="compras@pinturasandinas.test",
        condiciones_pago="Crédito a 30 días",
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def otro_proveedor(usuario):
    return Proveedor.objects.create(
        nombre="Distribuidora del Centro",
        rif="J-98765432-1",
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def compra(usuario, proveedor):
    return Compra.objects.create(
        numero_factura_proveedor="FAC-001",
        fecha_documento=date(2026, 1, 15),
        proveedor=proveedor,
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def detalle(usuario, compra, presentacion):
    return DetalleCompra.objects.create(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("10.000"),
        costo_unitario=Decimal("8.0000"),
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def segunda_presentacion(crear_presentacion, producto, otro_formato):
    return crear_presentacion(
        producto,
        otro_formato,
        sku="SKU-002",
        precio_venta=Decimal("5.00"),
    )
