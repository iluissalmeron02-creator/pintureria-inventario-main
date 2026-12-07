from decimal import Decimal

import pytest

from inventario.models import MovimientoInventario
from inventario.services import registrar_ajuste

TIPOS_ENTRADA = {
    MovimientoInventario.Tipo.ENTRADA_COMPRA,
    MovimientoInventario.Tipo.ANULACION_VENTA,
    MovimientoInventario.Tipo.AJUSTE_POSITIVO,
}


@pytest.mark.django_db
def test_secuencia_de_saldos_es_consistente(usuario, presentacion):
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad=Decimal("10.000"),
        motivo="Entrada inicial",
        usuario=usuario,
    )
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_negativo",
        cantidad=Decimal("3.000"),
        motivo="Corrección",
        usuario=usuario,
    )
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad=Decimal("5.000"),
        motivo="Reposición",
        usuario=usuario,
    )

    movimientos = list(MovimientoInventario.objects.order_by("id"))
    saldo = Decimal("0")

    for movimiento in movimientos:
        assert movimiento.saldo_anterior == saldo
        if movimiento.tipo in TIPOS_ENTRADA:
            saldo += movimiento.cantidad
        else:
            saldo -= movimiento.cantidad
        assert movimiento.saldo_resultante == saldo
        assert movimiento.saldo_resultante >= 0

    assert saldo == Decimal("12.000")
    assert presentacion.existencia_actual == saldo


@pytest.mark.django_db
def test_existencia_actual_usa_el_ultimo_movimiento(usuario, presentacion):
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad=Decimal("7.000"),
        motivo="Entrada",
        usuario=usuario,
    )
    registrar_ajuste(
        presentacion=presentacion,
        tipo="merma",
        cantidad=Decimal("2.000"),
        motivo="Derrame",
        usuario=usuario,
    )

    ultimo = MovimientoInventario.objects.order_by("-id").first()

    assert presentacion.existencia_actual == ultimo.saldo_resultante == Decimal("5.000")
