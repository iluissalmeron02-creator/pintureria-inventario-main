from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from catalogo.models import Presentacion
from compras.models import Compra, DetalleCompra
from inventario.models import MovimientoInventario
from inventario.services import saldo_actual

PRECISION_CANTIDAD = Decimal("0.001")
PRECISION_COSTO = Decimal("0.0001")


def _cuantizar(valor, precision: Decimal, campo: str) -> Decimal:
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({campo: "Debe ser un número."}) from None

    if not numero.is_finite():
        raise ValidationError({campo: "Debe ser un número finito."})

    return numero.quantize(precision, rounding=ROUND_HALF_UP)


def _validar_usuario(usuario) -> None:
    if usuario is None or usuario.pk is None:
        raise ValidationError({"usuario": "El usuario que registra la operación es obligatorio."})


def _calcular_costo_promedio(
    *,
    saldo_anterior: Decimal,
    costo_anterior: Decimal,
    cantidad: Decimal,
    costo_unitario: Decimal,
) -> Decimal:
    if saldo_anterior <= 0:
        return costo_unitario.quantize(PRECISION_COSTO, rounding=ROUND_HALF_UP)

    valor_anterior = saldo_anterior * costo_anterior
    valor_compra = cantidad * costo_unitario
    nuevo_costo = (valor_anterior + valor_compra) / (saldo_anterior + cantidad)
    return nuevo_costo.quantize(PRECISION_COSTO, rounding=ROUND_HALF_UP)


def crear_compra(
    *,
    proveedor,
    numero_factura_proveedor: str,
    fecha_documento,
    usuario,
) -> Compra:
    """Crea una compra en estado borrador."""
    if proveedor is None or proveedor.pk is None:
        raise ValidationError({"proveedor": "El proveedor debe estar guardado."})

    _validar_usuario(usuario)

    if not isinstance(numero_factura_proveedor, str) or not numero_factura_proveedor.strip():
        raise ValidationError({"numero_factura_proveedor": "El número de factura es obligatorio."})

    if not isinstance(fecha_documento, date):
        raise ValidationError({"fecha_documento": "La fecha del documento es obligatoria."})

    return Compra.objects.create(
        proveedor=proveedor,
        numero_factura_proveedor=numero_factura_proveedor.strip(),
        fecha_documento=fecha_documento,
        creado_por=usuario,
        actualizado_por=usuario,
    )


def agregar_detalle(
    *,
    compra: Compra,
    presentacion: Presentacion,
    cantidad,
    costo_unitario,
    usuario,
) -> DetalleCompra:
    """Agrega un renglón a un borrador de compra."""
    if compra is None or compra.pk is None:
        raise ValidationError({"compra": "La compra debe estar guardada."})

    if presentacion is None or presentacion.pk is None:
        raise ValidationError({"presentacion": "La presentación debe estar guardada."})

    _validar_usuario(usuario)

    cantidad = _cuantizar(cantidad, PRECISION_CANTIDAD, "cantidad")
    if cantidad <= 0:
        raise ValidationError({"cantidad": "La cantidad debe ser mayor que cero."})

    costo_unitario = _cuantizar(costo_unitario, PRECISION_COSTO, "costo_unitario")
    if costo_unitario < 0:
        raise ValidationError({"costo_unitario": "El costo unitario no puede ser negativo."})

    with transaction.atomic():
        compra_bloqueada = Compra.objects.select_for_update().get(pk=compra.pk)

        if compra_bloqueada.esta_confirmada:
            raise ValidationError({"compra": "La compra ya está confirmada."})

        if DetalleCompra.objects.filter(
            compra=compra_bloqueada,
            presentacion=presentacion,
        ).exists():
            raise ValidationError(
                {"presentacion": "La presentación ya está registrada en esta compra."}
            )

        return DetalleCompra.objects.create(
            compra=compra_bloqueada,
            presentacion=presentacion,
            cantidad=cantidad,
            costo_unitario=costo_unitario,
            creado_por=usuario,
            actualizado_por=usuario,
        )


def confirmar_compra(*, compra: Compra, usuario) -> Compra:
    """Confirma un borrador, genera el Kardex y recalcula el costo promedio."""
    if compra is None or compra.pk is None:
        raise ValidationError({"compra": "La compra debe estar guardada."})

    _validar_usuario(usuario)

    with transaction.atomic():
        compra_bloqueada = Compra.objects.select_for_update().get(pk=compra.pk)

        if compra_bloqueada.esta_confirmada:
            raise ValidationError({"compra": "La compra ya está confirmada."})

        detalles = list(
            DetalleCompra.objects.filter(compra=compra_bloqueada).order_by("presentacion_id")
        )
        if not detalles:
            raise ValidationError(
                {"detalles": "La compra debe tener al menos un renglón para confirmarse."}
            )

        ids_presentaciones = [detalle.presentacion_id for detalle in detalles]
        presentaciones = {
            presentacion.pk: presentacion
            for presentacion in Presentacion.objects.select_for_update()
            .filter(pk__in=ids_presentaciones)
            .order_by("pk")
        }

        if len(presentaciones) != len(set(ids_presentaciones)):
            raise ValidationError(
                {"presentaciones": "No se encontraron todas las presentaciones de la compra."}
            )

        ahora = timezone.now()

        for detalle in detalles:
            presentacion = presentaciones[detalle.presentacion_id]
            saldo_anterior = saldo_actual(presentacion)
            saldo_resultante = saldo_anterior + detalle.cantidad
            nuevo_costo = _calcular_costo_promedio(
                saldo_anterior=saldo_anterior,
                costo_anterior=presentacion.costo_promedio,
                cantidad=detalle.cantidad,
                costo_unitario=detalle.costo_unitario,
            )

            MovimientoInventario.objects.create(
                presentacion=presentacion,
                tipo=MovimientoInventario.Tipo.ENTRADA_COMPRA,
                cantidad=detalle.cantidad,
                saldo_anterior=saldo_anterior,
                saldo_resultante=saldo_resultante,
                detalle_compra=detalle,
                creado_por=usuario,
            )

            Presentacion.objects.filter(pk=presentacion.pk).update(
                costo_promedio=nuevo_costo,
                actualizado_en=ahora,
                actualizado_por=usuario,
            )

        Compra.objects.filter(pk=compra_bloqueada.pk).update(
            confirmada_en=ahora,
            actualizado_en=ahora,
            actualizado_por=usuario,
        )

        compra_bloqueada.refresh_from_db()

    return compra_bloqueada
