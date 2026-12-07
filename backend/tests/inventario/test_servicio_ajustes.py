from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from catalogo.models import Presentacion
from inventario.models import AjusteInventario, MovimientoInventario
from inventario.services import registrar_ajuste, saldo_actual


def test_existencia_inicial_es_cero(presentacion):
    assert presentacion.existencia_actual == Decimal("0")


@pytest.mark.django_db
def test_ajuste_positivo_crea_movimiento(usuario, presentacion):
    ajuste = registrar_ajuste(
        presentacion=presentacion,
        tipo=AjusteInventario.Tipo.AJUSTE_POSITIVO,
        cantidad=Decimal("3.000"),
        motivo="Conteo físico",
        usuario=usuario,
    )

    movimiento = MovimientoInventario.objects.get(ajuste_inventario=ajuste)

    assert movimiento.tipo == "ajuste_positivo"
    assert movimiento.cantidad == Decimal("3.000")
    assert movimiento.saldo_anterior == Decimal("0.000")
    assert movimiento.saldo_resultante == Decimal("3.000")
    assert movimiento.creado_por == usuario
    assert ajuste.creado_por == usuario
    assert ajuste.actualizado_por == usuario
    assert presentacion.existencia_actual == Decimal("3.000")


@pytest.mark.django_db
def test_ajuste_negativo_y_merma(usuario, presentacion):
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
        motivo="Corrección de conteo",
        usuario=usuario,
    )
    registrar_ajuste(
        presentacion=presentacion,
        tipo="merma",
        cantidad=Decimal("2.000"),
        motivo="Envase derramado",
        usuario=usuario,
    )

    movimientos = list(MovimientoInventario.objects.order_by("id"))
    assert [movimiento.saldo_resultante for movimiento in movimientos] == [
        Decimal("10.000"),
        Decimal("7.000"),
        Decimal("5.000"),
    ]
    assert presentacion.existencia_actual == Decimal("5.000")


@pytest.mark.django_db
def test_rechaza_stock_negativo(usuario, presentacion):
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad=Decimal("2.000"),
        motivo="Entrada inicial",
        usuario=usuario,
    )

    with pytest.raises(ValidationError):
        registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_negativo",
            cantidad=Decimal("3.000"),
            motivo="Corrección",
            usuario=usuario,
        )

    assert MovimientoInventario.objects.count() == 1
    assert AjusteInventario.objects.count() == 1
    assert presentacion.existencia_actual == Decimal("2.000")


@pytest.mark.parametrize("cantidad", [Decimal("0"), Decimal("-1"), "no-es-numero", None])
@pytest.mark.django_db
def test_rechaza_cantidad_invalida(cantidad, usuario, presentacion):
    with pytest.raises(ValidationError):
        registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_positivo",
            cantidad=cantidad,
            motivo="Conteo",
            usuario=usuario,
        )

    assert AjusteInventario.objects.count() == 0
    assert MovimientoInventario.objects.count() == 0


@pytest.mark.django_db
def test_rechaza_motivo_vacio(usuario, presentacion):
    with pytest.raises(ValidationError):
        registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_positivo",
            cantidad=Decimal("1.000"),
            motivo="   ",
            usuario=usuario,
        )

    assert AjusteInventario.objects.count() == 0


@pytest.mark.django_db
def test_rechaza_tipo_invalido(usuario, presentacion):
    with pytest.raises(ValidationError):
        registrar_ajuste(
            presentacion=presentacion,
            tipo="otro_tipo",
            cantidad=Decimal("1.000"),
            motivo="Conteo",
            usuario=usuario,
        )


@pytest.mark.django_db
def test_rechaza_presentacion_sin_guardar(usuario):
    presentacion = Presentacion(
        sku="SIN-GUARDAR",
        precio_venta=Decimal("1.00"),
        creado_por=usuario,
        actualizado_por=usuario,
        producto_id=1,
        formato_presentacion_id=1,
    )

    with pytest.raises(ValidationError):
        registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_positivo",
            cantidad=Decimal("1.000"),
            motivo="Conteo",
            usuario=usuario,
        )


@pytest.mark.django_db
def test_cuantiza_la_cantidad_y_limpia_el_motivo(usuario, presentacion):
    ajuste = registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad=Decimal("1.23456"),
        motivo="  Conteo  ",
        usuario=usuario,
    )

    assert ajuste.cantidad == Decimal("1.235")
    assert ajuste.motivo == "Conteo"
    assert ajuste.movimiento.get().cantidad == Decimal("1.235")


@pytest.mark.django_db
def test_atomicidad_si_falla_el_movimiento(usuario, presentacion, monkeypatch):
    def fallar(*args, **kwargs):
        raise RuntimeError("fallo al crear el movimiento")

    monkeypatch.setattr(MovimientoInventario.objects, "create", fallar)

    with pytest.raises(RuntimeError):
        registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_positivo",
            cantidad=Decimal("1.000"),
            motivo="Conteo",
            usuario=usuario,
        )

    assert AjusteInventario.objects.count() == 0
    assert MovimientoInventario.objects.count() == 0


@pytest.mark.django_db
def test_bloquea_la_presentacion_con_select_for_update(usuario, presentacion):
    with CaptureQueriesContext(connection) as consultas:
        registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_positivo",
            cantidad=Decimal("1.000"),
            motivo="Conteo",
            usuario=usuario,
        )

    assert any("FOR UPDATE" in consulta["sql"] for consulta in consultas.captured_queries)


@pytest.mark.django_db
def test_saldo_mas_reciente_desempata_por_id(usuario, presentacion):
    fecha = timezone.make_aware(datetime(2026, 1, 1, 12, 0, 0))

    with patch("django.utils.timezone.now", return_value=fecha):
        primero = registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_positivo",
            cantidad="2",
            motivo="Primer conteo",
            usuario=usuario,
        )
        segundo = registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_positivo",
            cantidad="3",
            motivo="Segundo conteo",
            usuario=usuario,
        )

    movimientos = list(
        MovimientoInventario.objects.filter(presentacion=presentacion).order_by("id")
    )
    assert movimientos[0].creado_en == movimientos[1].creado_en == fecha
    assert movimientos[0].id < movimientos[1].id
    assert saldo_actual(presentacion) == Decimal("5.000")
    assert presentacion.existencia_actual == Decimal("5.000")
    assert segundo.pk > primero.pk
