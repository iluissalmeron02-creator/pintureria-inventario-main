from decimal import Decimal

from ventas.models import DetalleVenta, Venta


def crear_venta_modelo(usuario, metodo_pago, **datos):
    valores = {
        "metodo_pago": metodo_pago,
        "tasa_cambio": Decimal("36.500000"),
        "creado_por": usuario,
        "actualizado_por": usuario,
    }
    valores.update(datos)
    return Venta.objects.create(**valores)


def crear_detalle_modelo(
    venta,
    presentacion,
    usuario,
    *,
    cantidad=Decimal("1.000"),
    precio_unitario=None,
    **datos,
):
    valores = {
        "venta": venta,
        "presentacion": presentacion,
        "cantidad": cantidad,
        "precio_unitario": (
            presentacion.precio_venta if precio_unitario is None else precio_unitario
        ),
        "creado_por": usuario,
        "actualizado_por": usuario,
    }
    valores.update(datos)
    return DetalleVenta.objects.create(**valores)
