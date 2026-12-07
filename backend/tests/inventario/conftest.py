from decimal import Decimal

import pytest

from inventario.models import AjusteInventario, MovimientoInventario


@pytest.fixture
def ajuste(usuario, presentacion):
    return AjusteInventario.objects.create(
        presentacion=presentacion,
        tipo=AjusteInventario.Tipo.AJUSTE_POSITIVO,
        cantidad=Decimal("5.000"),
        motivo="Conteo físico",
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.fixture
def movimiento(usuario, presentacion, ajuste):
    return MovimientoInventario.objects.create(
        presentacion=presentacion,
        tipo=MovimientoInventario.Tipo.AJUSTE_POSITIVO,
        cantidad=Decimal("5.000"),
        saldo_anterior=Decimal("0.000"),
        saldo_resultante=Decimal("5.000"),
        ajuste_inventario=ajuste,
        creado_por=usuario,
    )
