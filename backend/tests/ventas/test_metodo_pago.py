import pytest
from django.db import IntegrityError, transaction

from ventas.models import MetodoPago


@pytest.mark.django_db
def test_creacion_y_str(usuario_administrador, metodo_pago):
    assert metodo_pago.nombre == "Efectivo USD"
    assert str(metodo_pago) == "Efectivo USD"
    assert metodo_pago.creado_por == usuario_administrador
    assert metodo_pago.actualizado_por == usuario_administrador


@pytest.mark.django_db
def test_nombre_unico(usuario_administrador, metodo_pago):
    with pytest.raises(IntegrityError), transaction.atomic():
        MetodoPago.objects.create(
            nombre=metodo_pago.nombre,
            creado_por=usuario_administrador,
            actualizado_por=usuario_administrador,
        )


@pytest.mark.django_db
def test_auditoria_obligatoria(usuario_administrador):
    with pytest.raises(IntegrityError), transaction.atomic():
        MetodoPago.objects.create(nombre="Transferencia")


@pytest.mark.django_db
def test_auditoria_de_actualizacion_obligatoria(usuario_administrador):
    metodo = MetodoPago.objects.create(
        nombre="Punto de venta",
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        MetodoPago.objects.filter(pk=metodo.pk).update(actualizado_por=None)
