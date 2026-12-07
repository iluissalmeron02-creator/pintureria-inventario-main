from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from inventario.models import MovimientoInventario
from tests.ventas.helpers import crear_detalle_modelo, crear_venta_modelo
from ventas.models import DetalleVenta


@pytest.mark.django_db
def test_cantidad_positiva(usuario_administrador, metodo_pago, presentacion):
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)

    with pytest.raises(IntegrityError), transaction.atomic():
        crear_detalle_modelo(
            venta,
            presentacion,
            usuario_administrador,
            cantidad=Decimal("0.000"),
        )


@pytest.mark.django_db
def test_precio_no_negativo(usuario_administrador, metodo_pago, presentacion):
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)

    with pytest.raises(IntegrityError), transaction.atomic():
        crear_detalle_modelo(
            venta,
            presentacion,
            usuario_administrador,
            precio_unitario=Decimal("-0.01"),
        )


@pytest.mark.django_db
def test_unicidad_por_venta_y_presentacion(
    usuario_administrador,
    metodo_pago,
    presentacion,
):
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)
    crear_detalle_modelo(venta, presentacion, usuario_administrador)

    with pytest.raises(IntegrityError), transaction.atomic():
        crear_detalle_modelo(venta, presentacion, usuario_administrador)


@pytest.mark.django_db
def test_subtotal(usuario_administrador, metodo_pago, presentacion):
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)
    detalle = crear_detalle_modelo(
        venta,
        presentacion,
        usuario_administrador,
        cantidad=Decimal("2.500"),
        precio_unitario=Decimal("10.00"),
    )

    assert detalle.subtotal == Decimal("25.00")


@pytest.mark.django_db
def test_protege_la_presentacion(usuario_administrador, metodo_pago, presentacion):
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)
    crear_detalle_modelo(venta, presentacion, usuario_administrador)

    with pytest.raises(ProtectedError), transaction.atomic():
        presentacion.delete()


@pytest.mark.django_db
def test_bloquea_modificacion_y_borrado(usuario_administrador, metodo_pago, presentacion):
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)
    detalle = crear_detalle_modelo(venta, presentacion, usuario_administrador)

    detalle.cantidad = Decimal("2.000")
    with pytest.raises(ValidationError):
        detalle.save()

    with pytest.raises(ValidationError):
        detalle.delete()


@pytest.mark.django_db
def test_bloquea_altas_despues_de_movimientos(
    usuario_administrador,
    metodo_pago,
    presentacion,
    segunda_presentacion,
):
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)
    detalle = crear_detalle_modelo(venta, presentacion, usuario_administrador)

    MovimientoInventario.objects.create(
        presentacion=presentacion,
        tipo=MovimientoInventario.Tipo.SALIDA_VENTA,
        cantidad=Decimal("1.000"),
        saldo_anterior=Decimal("10.000"),
        saldo_resultante=Decimal("9.000"),
        detalle_venta=detalle,
        creado_por=usuario_administrador,
    )

    with pytest.raises(ValidationError):
        crear_detalle_modelo(venta, segunda_presentacion, usuario_administrador)

    assert DetalleVenta.objects.filter(venta=venta).count() == 1
