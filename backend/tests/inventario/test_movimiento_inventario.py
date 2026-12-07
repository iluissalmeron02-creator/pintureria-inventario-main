from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from inventario.models import MovimientoInventario


def construir_movimiento(usuario, presentacion, **datos):
    valores = {
        "presentacion": presentacion,
        "tipo": MovimientoInventario.Tipo.AJUSTE_POSITIVO,
        "cantidad": Decimal("1.000"),
        "saldo_anterior": Decimal("0.000"),
        "saldo_resultante": Decimal("1.000"),
        "creado_por": usuario,
    }
    valores.update(datos)
    return MovimientoInventario(**valores)


@pytest.mark.django_db
def test_crea_y_devuelve_texto(movimiento):
    assert "Ajuste positivo" in str(movimiento)
    assert "5.000" in str(movimiento)


@pytest.mark.django_db
def test_protege_la_presentacion(movimiento, presentacion):
    with pytest.raises(ProtectedError):
        presentacion.delete()


@pytest.mark.django_db
def test_tipo_invalido_falla(usuario, presentacion, ajuste):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario,
            presentacion,
            tipo="otro_tipo",
            ajuste_inventario=ajuste,
        ).save()


@pytest.mark.parametrize("cantidad", [Decimal("0"), Decimal("-1")])
@pytest.mark.django_db
def test_cantidad_debe_ser_positiva(cantidad, usuario, presentacion, ajuste):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario,
            presentacion,
            cantidad=cantidad,
            ajuste_inventario=ajuste,
        ).save()


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("saldo_anterior", Decimal("-1")),
        ("saldo_resultante", Decimal("-1")),
    ],
)
@pytest.mark.django_db
def test_saldos_no_pueden_ser_negativos(campo, valor, usuario, presentacion, ajuste):
    datos = {"ajuste_inventario": ajuste}
    datos[campo] = valor

    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(usuario, presentacion, **datos).save()


@pytest.mark.django_db
def test_saldo_resultante_debe_ser_coherente(usuario, presentacion, ajuste):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario,
            presentacion,
            cantidad=Decimal("1.000"),
            saldo_anterior=Decimal("0.000"),
            saldo_resultante=Decimal("5.000"),
            ajuste_inventario=ajuste,
        ).save()


@pytest.mark.django_db
def test_movimiento_de_ajuste_exige_origen(usuario, presentacion):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(usuario, presentacion, ajuste_inventario=None).save()


@pytest.mark.django_db
def test_no_permite_dos_movimientos_para_el_mismo_ajuste(usuario, presentacion, ajuste, movimiento):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario,
            presentacion,
            cantidad=Decimal("1.000"),
            saldo_anterior=Decimal("5.000"),
            saldo_resultante=Decimal("6.000"),
            ajuste_inventario=ajuste,
        ).save()


@pytest.mark.django_db
def test_movimiento_de_compra_exige_detalle_de_compra(usuario, presentacion):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_movimiento(
            usuario,
            presentacion,
            tipo=MovimientoInventario.Tipo.ENTRADA_COMPRA,
            cantidad=Decimal("1.000"),
            saldo_anterior=Decimal("0.000"),
            saldo_resultante=Decimal("1.000"),
        ).save()
