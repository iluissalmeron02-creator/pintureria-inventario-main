from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from inventario.models import AjusteInventario, MovimientoInventario
from inventario.services import registrar_ajuste


def construir_movimiento(usuario, presentacion, **datos):
    valores = {
        "presentacion": presentacion,
        "tipo": MovimientoInventario.Tipo.ENTRADA_COMPRA,
        "cantidad": Decimal("1.000"),
        "saldo_anterior": Decimal("0.000"),
        "saldo_resultante": Decimal("1.000"),
        "creado_por": usuario,
    }
    valores.update(datos)
    return MovimientoInventario(**valores)


@pytest.mark.django_db
def test_entrada_compra_con_detalle_es_valida(usuario, presentacion, detalle):
    movimiento = construir_movimiento(
        usuario,
        presentacion,
        detalle_compra=detalle,
    )
    movimiento.save()

    assert movimiento.detalle_compra == detalle
    assert movimiento.ajuste_inventario is None


@pytest.mark.django_db
def test_entrada_compra_exige_detalle(usuario, presentacion):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(usuario, presentacion, detalle_compra=None).save()


@pytest.mark.django_db
def test_entrada_compra_no_admite_ajuste(usuario, presentacion, detalle):
    ajuste = AjusteInventario.objects.create(
        presentacion=presentacion,
        tipo=AjusteInventario.Tipo.AJUSTE_POSITIVO,
        cantidad=Decimal("1.000"),
        motivo="Conteo",
        creado_por=usuario,
        actualizado_por=usuario,
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario,
            presentacion,
            detalle_compra=detalle,
            ajuste_inventario=ajuste,
        ).save()


@pytest.mark.django_db
def test_ajuste_conserva_su_origen(usuario, presentacion):
    ajuste = registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad=Decimal("1.000"),
        motivo="Conteo",
        usuario=usuario,
    )

    movimiento = MovimientoInventario.objects.get(ajuste_inventario=ajuste)

    assert movimiento.detalle_compra is None


@pytest.mark.django_db
def test_no_permite_dos_movimientos_para_el_mismo_detalle(usuario, presentacion, detalle):
    construir_movimiento(usuario, presentacion, detalle_compra=detalle).save()

    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario,
            presentacion,
            cantidad=Decimal("1.000"),
            saldo_anterior=Decimal("1.000"),
            saldo_resultante=Decimal("2.000"),
            detalle_compra=detalle,
        ).save()


@pytest.mark.django_db
def test_salida_venta_sin_detalle_es_rechazada(usuario, presentacion):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario,
            presentacion,
            tipo=MovimientoInventario.Tipo.SALIDA_VENTA,
            cantidad=Decimal("1.000"),
            saldo_anterior=Decimal("1.000"),
            saldo_resultante=Decimal("0.000"),
        ).save()
