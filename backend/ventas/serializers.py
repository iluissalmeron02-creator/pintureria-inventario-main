from rest_framework import serializers


class MetodoPagoSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    nombre = serializers.CharField(read_only=True)


class DetalleVentaSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    presentacion = serializers.IntegerField(source="presentacion_id", read_only=True)
    presentacion_nombre = serializers.CharField(
        source="presentacion.producto.nombre",
        read_only=True,
    )
    presentacion_sku = serializers.CharField(source="presentacion.sku", read_only=True)
    presentacion_formato = serializers.CharField(
        source="presentacion.formato_presentacion.nombre",
        read_only=True,
    )
    cantidad = serializers.DecimalField(max_digits=14, decimal_places=3, read_only=True)
    precio_unitario = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    subtotal = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)


class VentaSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    numero = serializers.IntegerField(read_only=True)
    uuid = serializers.UUIDField(read_only=True)
    metodo_pago = serializers.IntegerField(source="metodo_pago_id", read_only=True)
    metodo_pago_nombre = serializers.CharField(source="metodo_pago.nombre", read_only=True)
    tasa_cambio = serializers.DecimalField(max_digits=18, decimal_places=6, read_only=True)
    descuento_porcentaje = serializers.DecimalField(max_digits=5, decimal_places=2, read_only=True)
    subtotal = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    descuento_monto = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    total_usd = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    total_ves = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    esta_anulada = serializers.BooleanField(read_only=True)
    anulada_en = serializers.DateTimeField(read_only=True)
    motivo_anulacion = serializers.CharField(read_only=True)
    creado_en = serializers.DateTimeField(read_only=True)
    creado_por_nombre = serializers.CharField(source="creado_por.username", read_only=True)
    detalles = DetalleVentaSerializer(many=True, read_only=True)


class LineaVentaSerializer(serializers.Serializer):
    presentacion = serializers.IntegerField()
    cantidad = serializers.DecimalField(max_digits=14, decimal_places=3)


class CrearVentaSerializer(serializers.Serializer):
    metodo_pago = serializers.IntegerField()
    descuento_porcentaje = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        required=False,
        default="0.00",
    )
    lineas = LineaVentaSerializer(many=True)


class AnularVentaSerializer(serializers.Serializer):
    motivo = serializers.CharField(allow_blank=False)
