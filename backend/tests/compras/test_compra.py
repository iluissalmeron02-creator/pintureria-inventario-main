from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from compras.models import Compra, DetalleCompra


@pytest.mark.django_db
def test_borrador_por_defecto(compra):
    assert compra.confirmada_en is None
    assert compra.esta_confirmada is False
    assert compra.total == Decimal("0.00")


@pytest.mark.django_db
def test_factura_unica_por_proveedor(usuario, proveedor, compra):
    with pytest.raises(IntegrityError), transaction.atomic():
        Compra.objects.create(
            numero_factura_proveedor=compra.numero_factura_proveedor,
            fecha_documento=date(2026, 2, 1),
            proveedor=proveedor,
            creado_por=usuario,
            actualizado_por=usuario,
        )


@pytest.mark.django_db
def test_misma_factura_permitida_en_otro_proveedor(usuario, otro_proveedor, compra):
    otra = Compra.objects.create(
        numero_factura_proveedor=compra.numero_factura_proveedor,
        fecha_documento=date(2026, 2, 1),
        proveedor=otro_proveedor,
        creado_por=usuario,
        actualizado_por=usuario,
    )

    assert otra.pk is not None


@pytest.mark.django_db
def test_fecha_documento_es_obligatoria(usuario, proveedor):
    compra = Compra(
        numero_factura_proveedor="FAC-SIN-FECHA",
        proveedor=proveedor,
        creado_por=usuario,
        actualizado_por=usuario,
    )

    with pytest.raises(ValidationError):
        compra.full_clean()


@pytest.mark.django_db
def test_total_se_calcula_desde_los_detalles(
    usuario,
    compra,
    presentacion,
    segunda_presentacion,
):
    DetalleCompra.objects.create(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("10.000"),
        costo_unitario=Decimal("8.0000"),
        creado_por=usuario,
        actualizado_por=usuario,
    )
    DetalleCompra.objects.create(
        compra=compra,
        presentacion=segunda_presentacion,
        cantidad=Decimal("2.000"),
        costo_unitario=Decimal("1.5000"),
        creado_por=usuario,
        actualizado_por=usuario,
    )

    assert compra.total == Decimal("83.00")


@pytest.mark.django_db
def test_borrador_se_puede_eliminar_con_sus_detalles(compra, detalle):
    compra.delete()

    assert Compra.objects.filter(pk=compra.pk).exists() is False
    assert DetalleCompra.objects.filter(pk=detalle.pk).exists() is False


@pytest.mark.django_db
def test_compra_confirmada_no_se_elimina(usuario, proveedor):
    compra = Compra.objects.create(
        numero_factura_proveedor="FAC-CONFIRMADA",
        fecha_documento=date(2026, 1, 20),
        proveedor=proveedor,
        confirmada_en=timezone.now(),
        creado_por=usuario,
        actualizado_por=usuario,
    )

    with pytest.raises(ValidationError):
        compra.delete()

    assert Compra.objects.filter(pk=compra.pk).exists() is True


@pytest.mark.django_db
def test_compra_confirmada_no_se_modifica(usuario, proveedor):
    compra = Compra.objects.create(
        numero_factura_proveedor="FAC-CONFIRMADA",
        fecha_documento=date(2026, 1, 20),
        proveedor=proveedor,
        confirmada_en=timezone.now(),
        creado_por=usuario,
        actualizado_por=usuario,
    )
    compra.numero_factura_proveedor = "FAC-MODIFICADA"

    with pytest.raises(ValidationError):
        compra.save()
