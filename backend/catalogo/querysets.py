"""Consultas reutilizables del catálogo."""

from decimal import Decimal

from django.db.models import (
    BooleanField,
    Case,
    DecimalField,
    F,
    OuterRef,
    Q,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import Coalesce

from catalogo.models import Presentacion

CAMPO_CANTIDAD = DecimalField(max_digits=14, decimal_places=3)


def presentaciones_con_stock():
    """Devuelve presentaciones con existencia y alerta de stock en una sola consulta.

    La existencia se toma del último saldo del Kardex ordenado por id, igual que
    los servicios de inventario.
    """
    from inventario.models import MovimientoInventario

    ultimo_saldo = (
        MovimientoInventario.objects.filter(presentacion=OuterRef("pk"))
        .order_by("-id")
        .values("saldo_resultante")[:1]
    )

    existencia_anotada = Coalesce(
        Subquery(ultimo_saldo, output_field=CAMPO_CANTIDAD),
        Value(Decimal("0.000")),
        output_field=CAMPO_CANTIDAD,
    )

    return (
        Presentacion.objects.select_related(
            "producto",
            "producto__categoria",
            "producto__marca",
            "producto__color",
            "producto__acabado",
            "formato_presentacion",
            "formato_presentacion__unidad_medida",
        )
        .annotate(existencia_actual_anotada=existencia_anotada)
        .annotate(
            bajo_stock=Case(
                When(
                    Q(activo=True) & Q(existencia_actual_anotada__lte=F("stock_minimo")),
                    then=Value(True),
                ),
                default=Value(False),
                output_field=BooleanField(),
            )
        )
        .order_by("producto__nombre", "formato_presentacion__nombre", "id")
    )
