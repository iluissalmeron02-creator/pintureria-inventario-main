from datetime import date
from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from compras.models import Compra, DetalleCompra, Proveedor
from inventario.models import AjusteInventario, MovimientoInventario
from tests.ventas.helpers import crear_detalle_modelo, crear_venta_modelo


def construir_movimiento(usuario, presentacion, **datos):
    valores = {
        "presentacion": presentacion,
        "tipo": MovimientoInventario.Tipo.SALIDA_VENTA,
        "cantidad": Decimal("1.000"),
        "saldo_anterior": Decimal("10.000"),
        "saldo_resultante": Decimal("9.000"),
        "creado_por": usuario,
    }
    valores.update(datos)
    return MovimientoInventario(**valores)


@pytest.fixture
def venta_y_detalle(usuario_administrador, metodo_pago, presentacion):
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)
    detalle = crear_detalle_modelo(venta, presentacion, usuario_administrador)
    return venta, detalle


@pytest.fixture
def detalle_compra(usuario_administrador, presentacion):
    proveedor = Proveedor.objects.create(
        nombre="Proveedor de prueba",
        rif="J-00000000-1",
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )
    compra = Compra.objects.create(
        numero_factura_proveedor="FAC-TEST-001",
        fecha_documento=date(2026, 1, 1),
        proveedor=proveedor,
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )
    return DetalleCompra.objects.create(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("1.000"),
        costo_unitario=Decimal("8.0000"),
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )


@pytest.mark.django_db
def test_salida_venta_con_detalle_valido(
    usuario_administrador,
    presentacion,
    venta_y_detalle,
):
    _, detalle = venta_y_detalle
    movimiento = construir_movimiento(
        usuario_administrador,
        presentacion,
        detalle_venta=detalle,
    )
    movimiento.save()

    assert movimiento.detalle_venta == detalle
    assert movimiento.detalle_compra is None
    assert movimiento.ajuste_inventario is None


@pytest.mark.django_db
def test_anulacion_venta_con_detalle_valido(
    usuario_administrador,
    presentacion,
    venta_y_detalle,
):
    _, detalle = venta_y_detalle
    movimiento = construir_movimiento(
        usuario_administrador,
        presentacion,
        tipo=MovimientoInventario.Tipo.ANULACION_VENTA,
        saldo_anterior=Decimal("9.000"),
        saldo_resultante=Decimal("10.000"),
        detalle_venta=detalle,
    )
    movimiento.save()

    assert movimiento.tipo == MovimientoInventario.Tipo.ANULACION_VENTA
    assert movimiento.detalle_venta == detalle


@pytest.mark.django_db
def test_salida_venta_exige_detalle(usuario_administrador, presentacion):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(usuario_administrador, presentacion).save()


@pytest.mark.django_db
def test_rechaza_origen_de_compra_en_venta(
    usuario_administrador,
    presentacion,
    venta_y_detalle,
    detalle_compra,
):
    _, detalle = venta_y_detalle

    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario_administrador,
            presentacion,
            detalle_venta=detalle,
            detalle_compra=detalle_compra,
        ).save()


@pytest.mark.django_db
def test_rechaza_origen_de_ajuste_en_venta(
    usuario_administrador,
    presentacion,
    venta_y_detalle,
):
    _, detalle = venta_y_detalle
    ajuste = AjusteInventario.objects.create(
        presentacion=presentacion,
        tipo=AjusteInventario.Tipo.AJUSTE_POSITIVO,
        cantidad=Decimal("1.000"),
        motivo="Conteo",
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario_administrador,
            presentacion,
            detalle_venta=detalle,
            ajuste_inventario=ajuste,
        ).save()


@pytest.mark.django_db
def test_unicidad_detalle_venta_y_tipo(
    usuario_administrador,
    presentacion,
    venta_y_detalle,
):
    _, detalle = venta_y_detalle
    construir_movimiento(
        usuario_administrador,
        presentacion,
        detalle_venta=detalle,
    ).save()

    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario_administrador,
            presentacion,
            detalle_venta=detalle,
        ).save()


@pytest.mark.django_db
def test_permite_salida_y_anulacion_para_el_mismo_detalle(
    usuario_administrador,
    presentacion,
    venta_y_detalle,
):
    _, detalle = venta_y_detalle

    construir_movimiento(
        usuario_administrador,
        presentacion,
        detalle_venta=detalle,
    ).save()
    construir_movimiento(
        usuario_administrador,
        presentacion,
        tipo=MovimientoInventario.Tipo.ANULACION_VENTA,
        saldo_anterior=Decimal("9.000"),
        saldo_resultante=Decimal("10.000"),
        detalle_venta=detalle,
    ).save()

    assert MovimientoInventario.objects.filter(detalle_venta=detalle).count() == 2
