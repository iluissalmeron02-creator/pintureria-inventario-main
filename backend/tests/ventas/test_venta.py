from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from tests.ventas.helpers import crear_detalle_modelo, crear_venta_modelo
from ventas.models import Venta


@pytest.mark.django_db
def test_uuid_unico(usuario_administrador, metodo_pago):
    primera = crear_venta_modelo(usuario_administrador, metodo_pago)
    segunda = crear_venta_modelo(usuario_administrador, metodo_pago)

    assert primera.uuid != segunda.uuid

    with pytest.raises(IntegrityError), transaction.atomic():
        crear_venta_modelo(usuario_administrador, metodo_pago, uuid=primera.uuid)


@pytest.mark.django_db
def test_numero_unico_y_generado(usuario_administrador, metodo_pago):
    primera = crear_venta_modelo(usuario_administrador, metodo_pago)
    segunda = crear_venta_modelo(usuario_administrador, metodo_pago)

    assert primera.numero is not None
    assert segunda.numero == primera.numero + 1

    with pytest.raises(IntegrityError), transaction.atomic():
        crear_venta_modelo(
            usuario_administrador,
            metodo_pago,
            numero=primera.numero,
        )


@pytest.mark.django_db
def test_estado_vigente_y_anulado(usuario_administrador, metodo_pago):
    vigente = crear_venta_modelo(usuario_administrador, metodo_pago)

    assert vigente.esta_anulada is False

    anulada = crear_venta_modelo(
        usuario_administrador,
        metodo_pago,
        anulada_en=timezone.now(),
        motivo_anulacion="Error de cobro",
        anulada_por=usuario_administrador,
    )

    assert anulada.esta_anulada is True


@pytest.mark.django_db
def test_totales_calculados(usuario_administrador, metodo_pago, presentacion):
    venta = crear_venta_modelo(
        usuario_administrador,
        metodo_pago,
        descuento_porcentaje=Decimal("10.00"),
    )
    crear_detalle_modelo(
        venta,
        presentacion,
        usuario_administrador,
        cantidad=Decimal("2.000"),
        precio_unitario=Decimal("10.00"),
    )

    assert venta.subtotal == Decimal("20.00")
    assert venta.descuento_monto == Decimal("2.00")
    assert venta.total_usd == Decimal("18.00")
    assert venta.total_ves == Decimal("657.00")


@pytest.mark.django_db
def test_restriccion_de_anulacion(usuario_administrador, metodo_pago):
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)

    with pytest.raises(IntegrityError), transaction.atomic():
        Venta.objects.filter(pk=venta.pk).update(
            anulada_en=timezone.now(),
            motivo_anulacion=None,
            anulada_por=usuario_administrador,
        )

    with pytest.raises(IntegrityError), transaction.atomic():
        Venta.objects.filter(pk=venta.pk).update(
            anulada_en=timezone.now(),
            motivo_anulacion="   ",
            anulada_por=usuario_administrador,
        )

    with pytest.raises(IntegrityError), transaction.atomic():
        Venta.objects.filter(pk=venta.pk).update(
            anulada_en=timezone.now(),
            motivo_anulacion="Error",
            anulada_por=None,
        )

    with pytest.raises(IntegrityError), transaction.atomic():
        Venta.objects.filter(pk=venta.pk).update(motivo_anulacion="Error")


@pytest.mark.django_db
def test_bloquea_edicion_y_borrado(usuario_administrador, metodo_pago):
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)

    venta.descuento_porcentaje = Decimal("1.00")
    with pytest.raises(ValidationError):
        venta.save()

    with pytest.raises(ValidationError):
        venta.delete()
