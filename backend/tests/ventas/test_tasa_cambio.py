from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from ventas.models import TasaCambio
from ventas.services import registrar_tasa_cambio, tasa_del_dia


@pytest.mark.django_db
def test_fecha_unica(usuario_administrador, tasa_cambio):
    with pytest.raises(IntegrityError), transaction.atomic():
        TasaCambio.objects.create(
            fecha=tasa_cambio.fecha,
            valor=Decimal("40.000000"),
            creado_por=usuario_administrador,
            actualizado_por=usuario_administrador,
        )


@pytest.mark.django_db
def test_valor_positivo(usuario_administrador):
    with pytest.raises(IntegrityError), transaction.atomic():
        TasaCambio.objects.create(
            fecha=date(2026, 1, 1),
            valor=Decimal("0.000000"),
            creado_por=usuario_administrador,
            actualizado_por=usuario_administrador,
        )


@pytest.mark.django_db
def test_corrige_una_tasa_existente(usuario_administrador, otro_administrador, tasa_cambio):
    corregida = registrar_tasa_cambio(
        fecha=tasa_cambio.fecha,
        valor=Decimal("38.1234567"),
        usuario=usuario_administrador,
    )

    assert corregida.pk == tasa_cambio.pk
    assert corregida.valor == Decimal("38.123457")
    assert TasaCambio.objects.count() == 1
    assert corregida.creado_por == usuario_administrador

    corregida_otra_vez = registrar_tasa_cambio(
        fecha=tasa_cambio.fecha,
        valor=Decimal("39.000000"),
        usuario=otro_administrador,
    )

    assert corregida_otra_vez.creado_por == usuario_administrador
    assert corregida_otra_vez.actualizado_por == otro_administrador


@pytest.mark.django_db
def test_auditoria_al_crear(usuario_administrador):
    tasa = registrar_tasa_cambio(
        fecha=date(2026, 2, 1),
        valor=Decimal("36.500000"),
        usuario=usuario_administrador,
    )

    assert tasa.creado_por == usuario_administrador
    assert tasa.actualizado_por == usuario_administrador
    assert tasa.creado_en is not None
    assert tasa.actualizado_en is not None


@pytest.mark.django_db
def test_rechaza_usuarios_que_no_son_administradores(
    usuario_vendedor,
    usuario_almacenista,
    usuario_sin_rol,
):
    for usuario in (usuario_vendedor, usuario_almacenista, usuario_sin_rol, None):
        with pytest.raises(PermissionDenied):
            registrar_tasa_cambio(
                fecha=timezone.localdate(),
                valor=Decimal("36.500000"),
                usuario=usuario,
            )

    assert not TasaCambio.objects.exists()


@pytest.mark.django_db
def test_superusuario_pasa_aunque_no_este_en_el_grupo(superusuario):
    tasa = registrar_tasa_cambio(
        fecha=date(2026, 2, 2),
        valor=Decimal("36.500000"),
        usuario=superusuario,
    )

    assert tasa.creado_por == superusuario


@pytest.mark.django_db
def test_tasa_del_dia_usa_la_fecha_local(tasa_cambio):
    assert tasa_del_dia() == tasa_cambio
    assert tasa_del_dia(tasa_cambio.fecha) == tasa_cambio


@pytest.mark.django_db
def test_tasa_del_dia_sin_registro():
    with pytest.raises(ValidationError):
        tasa_del_dia(date(2026, 3, 1))


@pytest.mark.django_db
def test_valor_invalido(usuario_administrador):
    with pytest.raises(ValidationError):
        registrar_tasa_cambio(
            fecha=timezone.localdate(),
            valor=Decimal("-1"),
            usuario=usuario_administrador,
        )

    with pytest.raises(ValidationError):
        registrar_tasa_cambio(
            fecha=timezone.localdate(),
            valor="no-es-numero",
            usuario=usuario_administrador,
        )
