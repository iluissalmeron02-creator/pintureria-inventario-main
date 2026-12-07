from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection
from django.test.utils import CaptureQueriesContext

from inventario.models import MovimientoInventario
from inventario.services import saldo_actual
from ventas import services as ventas_services
from ventas.models import DetalleVenta, TasaCambio, Venta
from ventas.services import registrar_venta


@pytest.mark.django_db
def test_venta_con_una_linea(
    usuario_vendedor,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)

    venta = registrar_venta(
        usuario=usuario_vendedor,
        metodo_pago=metodo_pago,
        lineas=[{"presentacion": presentacion, "cantidad": Decimal("2.000")}],
    )

    assert venta.numero is not None
    assert venta.esta_anulada is False
    assert venta.tasa_cambio == Decimal("36.500000")
    assert venta.detalles.count() == 1

    detalle = venta.detalles.get()
    assert detalle.cantidad == Decimal("2.000")
    assert detalle.precio_unitario == presentacion.precio_venta
    assert saldo_actual(presentacion) == Decimal("8.000")

    movimiento = MovimientoInventario.objects.get(detalle_venta=detalle)
    assert movimiento.tipo == MovimientoInventario.Tipo.SALIDA_VENTA
    assert movimiento.saldo_anterior == Decimal("10.000")
    assert movimiento.saldo_resultante == Decimal("8.000")
    assert movimiento.creado_por == usuario_vendedor


@pytest.mark.django_db
def test_venta_con_varias_presentaciones(
    usuario_vendedor,
    metodo_pago,
    tasa_cambio,
    presentacion,
    segunda_presentacion,
    dar_stock,
):
    dar_stock(presentacion)
    dar_stock(segunda_presentacion, Decimal("5.000"))

    venta = registrar_venta(
        usuario=usuario_vendedor,
        metodo_pago=metodo_pago,
        lineas=[
            {"presentacion": presentacion, "cantidad": Decimal("2.000")},
            {"presentacion": segunda_presentacion, "cantidad": Decimal("3.000")},
        ],
    )

    assert venta.detalles.count() == 2
    assert saldo_actual(presentacion) == Decimal("8.000")
    assert saldo_actual(segunda_presentacion) == Decimal("2.000")


@pytest.mark.django_db
def test_rechazo_sin_tasa_del_dia(
    usuario_vendedor,
    metodo_pago,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)

    with pytest.raises(ValidationError):
        registrar_venta(
            usuario=usuario_vendedor,
            metodo_pago=metodo_pago,
            lineas=[{"presentacion": presentacion, "cantidad": Decimal("1.000")}],
        )

    assert not Venta.objects.exists()
    assert saldo_actual(presentacion) == Decimal("10.000")


@pytest.mark.django_db
def test_rechazo_sin_stock_suficiente(
    usuario_vendedor,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion, Decimal("1.000"))

    with pytest.raises(ValidationError):
        registrar_venta(
            usuario=usuario_vendedor,
            metodo_pago=metodo_pago,
            lineas=[{"presentacion": presentacion, "cantidad": Decimal("2.000")}],
        )

    assert not Venta.objects.exists()
    assert saldo_actual(presentacion) == Decimal("1.000")


@pytest.mark.django_db
def test_rechazo_de_cantidades_invalidas(
    usuario_vendedor,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)

    for cantidad in (Decimal("0"), Decimal("-1"), "no-es-numero"):
        with pytest.raises(ValidationError):
            registrar_venta(
                usuario=usuario_vendedor,
                metodo_pago=metodo_pago,
                lineas=[{"presentacion": presentacion, "cantidad": cantidad}],
            )

    assert not Venta.objects.exists()


@pytest.mark.django_db
def test_rechazo_de_presentacion_duplicada(
    usuario_vendedor,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)

    with pytest.raises(ValidationError):
        registrar_venta(
            usuario=usuario_vendedor,
            metodo_pago=metodo_pago,
            lineas=[
                {"presentacion": presentacion, "cantidad": Decimal("1.000")},
                {"presentacion": presentacion, "cantidad": Decimal("2.000")},
            ],
        )

    assert not Venta.objects.exists()


@pytest.mark.django_db
def test_rechazo_sin_renglones(usuario_vendedor, metodo_pago, tasa_cambio):
    for lineas in ([], None):
        with pytest.raises(ValidationError):
            registrar_venta(
                usuario=usuario_vendedor,
                metodo_pago=metodo_pago,
                lineas=lineas,
            )

    assert not Venta.objects.exists()


@pytest.mark.django_db
def test_snapshots_de_precio_y_tasa(
    usuario_vendedor,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)

    venta = registrar_venta(
        usuario=usuario_vendedor,
        metodo_pago=metodo_pago,
        lineas=[{"presentacion": presentacion, "cantidad": Decimal("1.000")}],
    )

    presentacion.precio_venta = Decimal("99.00")
    presentacion.save()
    TasaCambio.objects.filter(pk=tasa_cambio.pk).update(valor=Decimal("50.000000"))

    venta.refresh_from_db()
    detalle = venta.detalles.get()

    assert detalle.precio_unitario == Decimal("10.00")
    assert venta.tasa_cambio == Decimal("36.500000")


@pytest.mark.django_db
def test_descuento_permitido_y_rechazado_para_vendedor(
    usuario_vendedor,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
    configuracion,
):
    dar_stock(presentacion, Decimal("20.000"))

    venta = registrar_venta(
        usuario=usuario_vendedor,
        metodo_pago=metodo_pago,
        lineas=[{"presentacion": presentacion, "cantidad": Decimal("1.000")}],
        descuento_porcentaje=Decimal("5.00"),
    )
    assert venta.descuento_porcentaje == Decimal("5.00")

    with pytest.raises(ValidationError):
        registrar_venta(
            usuario=usuario_vendedor,
            metodo_pago=metodo_pago,
            lineas=[{"presentacion": presentacion, "cantidad": Decimal("1.000")}],
            descuento_porcentaje=Decimal("5.01"),
        )

    assert Venta.objects.count() == 1


@pytest.mark.django_db
def test_administrador_puede_aplicar_cualquier_descuento(
    usuario_administrador,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)

    venta = registrar_venta(
        usuario=usuario_administrador,
        metodo_pago=metodo_pago,
        lineas=[{"presentacion": presentacion, "cantidad": Decimal("1.000")}],
        descuento_porcentaje=Decimal("100.00"),
    )

    assert venta.descuento_porcentaje == Decimal("100.00")


@pytest.mark.django_db
def test_atomicidad_si_falla_un_movimiento(
    usuario_vendedor,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
    monkeypatch,
):
    dar_stock(presentacion)

    class ManagerQueFalla:
        def create(self, **kwargs):
            raise RuntimeError("Fallo simulado al crear el Kardex")

    class MovimientoQueFalla:
        objects = ManagerQueFalla()
        Tipo = MovimientoInventario.Tipo

    monkeypatch.setattr(ventas_services, "MovimientoInventario", MovimientoQueFalla)

    with pytest.raises(RuntimeError):
        registrar_venta(
            usuario=usuario_vendedor,
            metodo_pago=metodo_pago,
            lineas=[{"presentacion": presentacion, "cantidad": Decimal("2.000")}],
        )

    assert not Venta.objects.exists()
    assert not DetalleVenta.objects.exists()
    assert not MovimientoInventario.objects.filter(
        tipo=MovimientoInventario.Tipo.SALIDA_VENTA
    ).exists()
    assert saldo_actual(presentacion) == Decimal("10.000")


@pytest.mark.django_db
def test_bloquea_presentaciones_con_for_update(
    usuario_vendedor,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)

    with CaptureQueriesContext(connection) as consultas:
        registrar_venta(
            usuario=usuario_vendedor,
            metodo_pago=metodo_pago,
            lineas=[{"presentacion": presentacion, "cantidad": Decimal("1.000")}],
        )

    assert any("FOR UPDATE" in consulta["sql"] for consulta in consultas.captured_queries)


@pytest.mark.django_db
def test_rechazo_para_almacenista_o_usuario_sin_rol(
    usuario_almacenista,
    usuario_sin_rol,
    metodo_pago,
    tasa_cambio,
    presentacion,
    dar_stock,
):
    dar_stock(presentacion)

    for usuario in (usuario_almacenista, usuario_sin_rol, None):
        with pytest.raises(PermissionDenied):
            registrar_venta(
                usuario=usuario,
                metodo_pago=metodo_pago,
                lineas=[{"presentacion": presentacion, "cantidad": Decimal("1.000")}],
            )

    assert not Venta.objects.exists()
