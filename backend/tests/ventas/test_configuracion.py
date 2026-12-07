from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction

from comun.models import Configuracion
from ventas.services import actualizar_configuracion, configuracion_actual


@pytest.mark.django_db
def test_singleton_id_1_y_valor_por_defecto(usuario_administrador):
    configuracion = Configuracion.objects.create(
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )

    assert configuracion.pk == 1
    assert configuracion.descuento_maximo_vendedor == Decimal("5.00")


@pytest.mark.django_db
def test_rechaza_otro_id(usuario_administrador):
    Configuracion.objects.create(
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        Configuracion.objects.create(
            id=2,
            creado_por=usuario_administrador,
            actualizado_por=usuario_administrador,
        )


@pytest.mark.django_db
def test_rango_0_a_100(usuario_administrador):
    with pytest.raises(IntegrityError), transaction.atomic():
        Configuracion.objects.create(
            descuento_maximo_vendedor=Decimal("100.01"),
            creado_por=usuario_administrador,
            actualizado_por=usuario_administrador,
        )

    with pytest.raises(IntegrityError), transaction.atomic():
        Configuracion.objects.create(
            descuento_maximo_vendedor=Decimal("-0.01"),
            creado_por=usuario_administrador,
            actualizado_por=usuario_administrador,
        )


@pytest.mark.django_db
def test_instancia_transitoria_si_no_existe_fila():
    configuracion = configuracion_actual()

    assert configuracion._state.adding is True
    assert configuracion.descuento_maximo_vendedor == Decimal("5.00")
    assert not Configuracion.objects.exists()


@pytest.mark.django_db
def test_creacion_y_actualizacion_con_auditoria(usuario_administrador, otro_administrador):
    creada = actualizar_configuracion(
        descuento_maximo_vendedor=Decimal("7.50"),
        usuario=usuario_administrador,
    )

    assert creada.pk == 1
    assert creada.descuento_maximo_vendedor == Decimal("7.50")
    assert creada.creado_por == usuario_administrador
    assert creada.actualizado_por == usuario_administrador

    actualizada = actualizar_configuracion(
        descuento_maximo_vendedor=Decimal("10"),
        usuario=otro_administrador,
    )

    assert actualizada.pk == 1
    assert actualizada.creado_por == usuario_administrador
    assert actualizada.actualizado_por == otro_administrador
    assert Configuracion.objects.count() == 1


@pytest.mark.django_db
def test_solo_administrador(usuario_vendedor, usuario_almacenista, usuario_sin_rol):
    for usuario in (usuario_vendedor, usuario_almacenista, usuario_sin_rol, None):
        with pytest.raises(PermissionDenied):
            actualizar_configuracion(
                descuento_maximo_vendedor=Decimal("4.00"),
                usuario=usuario,
            )


@pytest.mark.django_db
def test_valor_fuera_de_rango_en_servicio(usuario_administrador):
    with pytest.raises(ValidationError):
        actualizar_configuracion(
            descuento_maximo_vendedor=Decimal("101"),
            usuario=usuario_administrador,
        )

    assert not Configuracion.objects.exists()
