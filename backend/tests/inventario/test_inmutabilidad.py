from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from inventario.models import AjusteInventario, MovimientoInventario


@pytest.mark.django_db
def test_ajuste_no_se_puede_modificar(ajuste):
    ajuste.cantidad = Decimal("6.000")

    with pytest.raises(ValidationError):
        ajuste.save()


@pytest.mark.django_db
def test_ajuste_no_se_puede_eliminar(ajuste):
    with pytest.raises(ValidationError):
        ajuste.delete()


@pytest.mark.django_db
def test_ajuste_no_se_puede_actualizar_por_queryset(ajuste):
    with pytest.raises(ValidationError):
        AjusteInventario.objects.filter(pk=ajuste.pk).update(cantidad=Decimal("6.000"))


@pytest.mark.django_db
def test_ajuste_no_se_puede_eliminar_por_queryset(ajuste):
    with pytest.raises(ValidationError):
        AjusteInventario.objects.filter(pk=ajuste.pk).delete()


@pytest.mark.django_db
def test_movimiento_no_se_puede_modificar(movimiento):
    movimiento.cantidad = Decimal("6.000")

    with pytest.raises(ValidationError):
        movimiento.save()


@pytest.mark.django_db
def test_movimiento_no_se_puede_eliminar(movimiento):
    with pytest.raises(ValidationError):
        movimiento.delete()


@pytest.mark.django_db
def test_movimiento_no_se_puede_actualizar_por_queryset(movimiento):
    with pytest.raises(ValidationError):
        MovimientoInventario.objects.filter(pk=movimiento.pk).update(cantidad=Decimal("6.000"))


@pytest.mark.django_db
def test_movimiento_no_se_puede_eliminar_por_queryset(movimiento):
    with pytest.raises(ValidationError):
        MovimientoInventario.objects.filter(pk=movimiento.pk).delete()
