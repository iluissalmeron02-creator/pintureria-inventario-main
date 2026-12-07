from rest_framework import serializers

from compras.models import Proveedor


class ProveedorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proveedor
        fields = (
            "id",
            "nombre",
            "rif",
            "contacto_nombre",
            "telefono",
            "email",
            "condiciones_pago",
            "activo",
            "creado_en",
            "actualizado_en",
        )
        read_only_fields = ("id", "creado_en", "actualizado_en")

    def validate_rif(self, valor):
        consulta = Proveedor.objects.filter(rif__iexact=valor)
        if self.instance is not None:
            consulta = consulta.exclude(pk=self.instance.pk)
        if consulta.exists():
            existente = consulta.first()
            estado = "activo" if existente.activo else "inactivo"
            raise serializers.ValidationError(
                f"Ya existe un proveedor con este RIF; su estado es {estado}."
            )
        return valor


class DetalleCompraSerializer(serializers.Serializer):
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
    costo_unitario = serializers.DecimalField(max_digits=12, decimal_places=4, read_only=True)
    subtotal = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)


class CompraSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    numero_factura_proveedor = serializers.CharField(read_only=True)
    fecha_documento = serializers.DateField(read_only=True)
    proveedor = serializers.IntegerField(source="proveedor_id", read_only=True)
    proveedor_nombre = serializers.CharField(source="proveedor.nombre", read_only=True)
    confirmada_en = serializers.DateTimeField(read_only=True)
    esta_confirmada = serializers.BooleanField(read_only=True)
    total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    creado_en = serializers.DateTimeField(read_only=True)
    creado_por_nombre = serializers.CharField(source="creado_por.username", read_only=True)
    detalles = DetalleCompraSerializer(many=True, read_only=True)


class LineaCompraSerializer(serializers.Serializer):
    presentacion = serializers.IntegerField()
    cantidad = serializers.DecimalField(max_digits=14, decimal_places=3)
    costo_unitario = serializers.DecimalField(max_digits=12, decimal_places=4)


class CrearCompraSerializer(serializers.Serializer):
    proveedor = serializers.IntegerField()
    numero_factura_proveedor = serializers.CharField(max_length=50)
    fecha_documento = serializers.DateField()
    lineas = LineaCompraSerializer(many=True, required=False, default=list)


class AgregarDetalleCompraSerializer(LineaCompraSerializer):
    pass
