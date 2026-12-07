from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection
from django.test.utils import CaptureQueriesContext

from catalogo.models import Presentacion
from inventario.models import MovimientoInventario
from inventario.services import saldo_actual
from ventas.services import anular_venta, registrar_venta


def crear_venta(usuario, metodo_pago, presentacion, cantidad=Decimal("2.000")):
    return registrar_venta(
        usuario=usuario,
        metodo_pago=metodo_pago,
        lineas=[{"presentacion": presentacion, "cantidad": cantidad}],
    )


@pytest.mark.django_db
def test_solo_administrador_puede_anular(
    usuario_administrador,
    usuario_vendedor,
    usuario_almacenista,
    usuario_sin_rol,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)
    venta = crear_venta(usuario_administrador, metodo_pago, presentacion)

    for usuario in (usuario_vendedor, usuario_almacenista, usuario_sin_rol, None):
        with pytest.raises(PermissionDenied):
            anular_venta(venta=venta, motivo="Error de cobro", usuario=usuario)

    venta.refresh_from_db()
    assert venta.esta_anulada is False


@pytest.mark.django_db
def test_motivo_obligatorio(
    usuario_administrador,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)
    venta = crear_venta(usuario_administrador, metodo_pago, presentacion)

    for motivo in ("", "   ", None):
        with pytest.raises(ValidationError):
            anular_venta(venta=venta, motivo=motivo, usuario=usuario_administrador)

    venta.refresh_from_db()
    assert venta.esta_anulada is False


@pytest.mark.django_db
def test_rechaza_doble_anulacion(
    usuario_administrador,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)
    venta = crear_venta(usuario_administrador, metodo_pago, presentacion)

    anulada = anular_venta(
        venta=venta,
        motivo="Error de cobro",
        usuario=usuario_administrador,
    )

    with pytest.raises(ValidationError):
        anular_venta(
            venta=anulada,
            motivo="Otro motivo",
            usuario=usuario_administrador,
        )

    assert (
        MovimientoInventario.objects.filter(
            detalle_venta__venta=venta,
            tipo=MovimientoInventario.Tipo.ANULACION_VENTA,
        ).count()
        == 1
    )


@pytest.mark.django_db
def test_stock_restaurado_y_movimientos_conservados(
    usuario_administrador,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)
    venta = crear_venta(usuario_administrador, metodo_pago, presentacion)
    detalle = venta.detalles.get()

    assert saldo_actual(presentacion) == Decimal("8.000")

    anulada = anular_venta(
        venta=venta,
        motivo="Error de cobro",
        usuario=usuario_administrador,
    )

    assert saldo_actual(presentacion) == Decimal("10.000")
    assert anulada.esta_anulada is True
    assert anulada.motivo_anulacion == "Error de cobro"
    assert anulada.anulada_por == usuario_administrador

    movimientos = list(MovimientoInventario.objects.filter(detalle_venta=detalle).order_by("id"))
    assert [movimiento.tipo for movimiento in movimientos] == [
        MovimientoInventario.Tipo.SALIDA_VENTA,
        MovimientoInventario.Tipo.ANULACION_VENTA,
    ]
    assert movimientos[1].saldo_anterior == Decimal("8.000")
    assert movimientos[1].saldo_resultante == Decimal("10.000")


@pytest.mark.django_db
def test_costo_promedio_sin_cambios(
    usuario_administrador,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    Presentacion.objects.filter(pk=presentacion.pk).update(costo_promedio=Decimal("4.2500"))
    presentacion.refresh_from_db()
    dar_stock(presentacion)
    venta = crear_venta(usuario_administrador, metodo_pago, presentacion)

    anular_venta(
        venta=venta,
        motivo="Error de cobro",
        usuario=usuario_administrador,
    )

    presentacion.refresh_from_db()
    assert presentacion.costo_promedio == Decimal("4.2500")


@pytest.mark.django_db
def test_bloquea_venta_y_presentaciones(
    usuario_administrador,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)
    venta = crear_venta(usuario_administrador, metodo_pago, presentacion)

    with CaptureQueriesContext(connection) as consultas:
        anular_venta(
            venta=venta,
            motivo="Error de cobro",
            usuario=usuario_administrador,
        )

    consultas_con_bloqueo = [
        consulta["sql"]
        for consulta in consultas.captured_queries
        if "FOR UPDATE" in consulta["sql"]
    ]
    assert len(consultas_con_bloqueo) >= 2
