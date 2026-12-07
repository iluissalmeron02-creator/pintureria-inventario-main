"""Consultas optimizadas para las lecturas del inventario."""

from inventario.models import AjusteInventario, MovimientoInventario


def movimientos_con_origen():
    return MovimientoInventario.objects.select_related(
        "presentacion",
        "presentacion__producto",
        "presentacion__producto__categoria",
        "presentacion__producto__marca",
        "presentacion__formato_presentacion",
        "creado_por",
        "detalle_compra",
        "detalle_compra__compra",
        "detalle_venta",
        "detalle_venta__venta",
        "ajuste_inventario",
    ).order_by("-id")


def ajustes_con_origen():
    return (
        AjusteInventario.objects.select_related(
            "presentacion",
            "presentacion__producto",
            "presentacion__formato_presentacion",
            "creado_por",
        )
        .prefetch_related("movimiento")
        .order_by("-id")
    )
