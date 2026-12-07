from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from compras.models import Compra, DetalleCompra


def construir_detalle(usuario, compra, presentacion, **datos):
    valores = {
        "compra": compra,
        "presentacion": presentacion,
        "cantidad": Decimal("1.000"),
        "costo_unitario": Decimal("1.0000"),
        "creado_por": usuario,
        "actualizado_por": usuario,
    }
    valores.update(datos)
    return DetalleCompra(**valores)


@pytest.mark.django_db
def test_subtotal_calculado(detalle):
    assert detalle.subtotal == Decimal("80.00")
    assert "10.000" in str(detalle)


@pytest.mark.parametrize("cantidad", [Decimal("0"), Decimal("-1")])
@pytest.mark.django_db
def test_cantidad_debe_ser_positiva(cantidad, usuario, compra, presentacion):
    detalle = construir_detalle(usuario, compra, presentacion, cantidad=cantidad)

    with pytest.raises(ValidationError):
        detalle.full_clean()

    with pytest.raises(IntegrityError), transaction.atomic():
        detalle.save()


@pytest.mark.django_db
def test_costo_no_puede_ser_negativo(usuario, compra, presentacion):
    detalle = construir_detalle(
        usuario,
        compra,
        presentacion,
        costo_unitario=Decimal("-0.0001"),
    )

    with pytest.raises(ValidationError):
        detalle.full_clean()

    with pytest.raises(IntegrityError), transaction.atomic():
        detalle.save()


@pytest.mark.django_db
def test_presentacion_unica_por_compra(usuario, compra, presentacion, detalle):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_detalle(usuario, compra, presentacion).save()


@pytest.mark.django_db
def test_no_se_agrega_detalle_a_compra_confirmada(usuario, proveedor, presentacion):
    compra = Compra.objects.create(
        numero_factura_proveedor="FAC-CERRADA",
        fecha_documento=timezone.now().date(),
        proveedor=proveedor,
        confirmada_en=timezone.now(),
        creado_por=usuario,
        actualizado_por=usuario,
    )

    with pytest.raises(ValidationError):
        construir_detalle(usuario, compra, presentacion).save()


@pytest.mark.django_db
def test_no_se_modifica_ni_elimina_detalle_de_compra_confirmada(detalle):
    Compra.objects.filter(pk=detalle.compra_id).update(confirmada_en=timezone.now())

    detalle.cantidad = Decimal("20.000")
    with pytest.raises(ValidationError):
        detalle.save()

    with pytest.raises(ValidationError):
        detalle.delete()


@pytest.mark.django_db
def test_protege_la_presentacion(detalle, presentacion):
    with pytest.raises(ProtectedError):
        presentacion.delete()
