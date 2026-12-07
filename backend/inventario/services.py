from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction

from catalogo.models import Presentacion
from inventario.models import (
    TIPOS_AJUSTE,
    AjusteInventario,
    MovimientoInventario,
)

PRECISION_CANTIDAD = Decimal("0.001")


def _cuantizar_cantidad(valor) -> Decimal:
    try:
        cantidad = Decimal(str(valor))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({"cantidad": "La cantidad debe ser un número."}) from None

    if not cantidad.is_finite():
        raise ValidationError({"cantidad": "La cantidad debe ser un número finito."})

    return cantidad.quantize(PRECISION_CANTIDAD, rounding=ROUND_HALF_UP)


def saldo_actual(presentacion: Presentacion) -> Decimal:
    saldo = (
        MovimientoInventario.objects.filter(presentacion=presentacion)
        .order_by("-id")
        .values_list("saldo_resultante", flat=True)
        .first()
    )
    return saldo if saldo is not None else Decimal("0.000")


def registrar_ajuste(
    *,
    presentacion: Presentacion,
    tipo: str,
    cantidad,
    motivo: str,
    usuario,
) -> AjusteInventario:
    """Registra un ajuste o merma y su movimiento de Kardex en una sola transacción."""
    if tipo not in TIPOS_AJUSTE:
        raise ValidationError({"tipo": "Tipo de ajuste inválido."})

    if presentacion.pk is None:
        raise ValidationError({"presentacion": "La presentación debe estar guardada."})

    if usuario is None or usuario.pk is None:
        raise ValidationError({"usuario": "El usuario que registra el ajuste es obligatorio."})

    cantidad = _cuantizar_cantidad(cantidad)
    if cantidad <= 0:
        raise ValidationError({"cantidad": "La cantidad debe ser mayor que cero."})

    if not isinstance(motivo, str) or not motivo.strip():
        raise ValidationError({"motivo": "El motivo es obligatorio."})

    with transaction.atomic():
        presentacion_bloqueada = Presentacion.objects.select_for_update().get(pk=presentacion.pk)
        saldo_anterior = saldo_actual(presentacion_bloqueada)

        if tipo == "ajuste_positivo":
            saldo_resultante = saldo_anterior + cantidad
        else:
            saldo_resultante = saldo_anterior - cantidad

        if saldo_resultante < 0:
            raise ValidationError({"cantidad": "El ajuste dejaría la existencia en negativo."})

        ajuste = AjusteInventario.objects.create(
            presentacion=presentacion_bloqueada,
            tipo=tipo,
            cantidad=cantidad,
            motivo=motivo.strip(),
            creado_por=usuario,
            actualizado_por=usuario,
        )

        MovimientoInventario.objects.create(
            presentacion=presentacion_bloqueada,
            tipo=tipo,
            cantidad=cantidad,
            saldo_anterior=saldo_anterior,
            saldo_resultante=saldo_resultante,
            ajuste_inventario=ajuste,
            creado_por=usuario,
        )

    return ajuste
