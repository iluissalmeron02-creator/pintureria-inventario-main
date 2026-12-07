"""Serializers de consulta y registro de ajustes de inventario."""

from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from catalogo.models import Presentacion
from inventario.models import TIPOS_AJUSTE, TIPOS_ENTRADA, AjusteInventario, MovimientoInventario
from inventario.services import registrar_ajuste


def _nombre_usuario(usuario):
    return usuario.get_full_name().strip() or usuario.get_username()


class MovimientoInventarioSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)
    signo = serializers.SerializerMethodField()
    presentacion_sku = serializers.CharField(source="presentacion.sku", read_only=True)
    producto_nombre = serializers.CharField(source="presentacion.producto.nombre", read_only=True)
    formato_presentacion_nombre = serializers.CharField(
        source="presentacion.formato_presentacion.nombre",
        read_only=True,
    )
    creado_por_nombre = serializers.SerializerMethodField()
    origen = serializers.SerializerMethodField()

    class Meta:
        model = MovimientoInventario
        fields = (
            "id",
            "creado_en",
            "tipo",
            "tipo_display",
            "signo",
            "cantidad",
            "saldo_anterior",
            "saldo_resultante",
            "presentacion",
            "presentacion_sku",
            "producto_nombre",
            "formato_presentacion_nombre",
            "creado_por",
            "creado_por_nombre",
            "origen",
        )

    def get_signo(self, obj):
        return 1 if obj.tipo in TIPOS_ENTRADA else -1

    def get_creado_por_nombre(self, obj):
        return _nombre_usuario(obj.creado_por)

    def get_origen(self, obj):
        if obj.detalle_compra_id is not None:
            compra = obj.detalle_compra.compra
            referencia = compra.numero_factura_proveedor.strip() or f"Compra {compra.pk}"
            return {
                "tipo": "compra",
                "id": compra.pk,
                "referencia": referencia,
                "motivo": None,
            }

        if obj.detalle_venta_id is not None:
            venta = obj.detalle_venta.venta
            return {
                "tipo": "venta",
                "id": venta.pk,
                "referencia": f"Venta {venta.numero}",
                "motivo": None,
            }

        ajuste = obj.ajuste_inventario
        return {
            "tipo": "ajuste",
            "id": ajuste.pk,
            "referencia": f"Ajuste {ajuste.pk}",
            "motivo": ajuste.motivo,
        }


class AjusteInventarioSerializer(serializers.ModelSerializer):
    presentacion = serializers.PrimaryKeyRelatedField(queryset=Presentacion.objects.all())
    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)
    presentacion_sku = serializers.CharField(source="presentacion.sku", read_only=True)
    producto_nombre = serializers.CharField(source="presentacion.producto.nombre", read_only=True)
    formato_presentacion_nombre = serializers.CharField(
        source="presentacion.formato_presentacion.nombre",
        read_only=True,
    )
    creado_por = serializers.IntegerField(source="creado_por_id", read_only=True)
    creado_por_nombre = serializers.SerializerMethodField()
    movimiento_id = serializers.SerializerMethodField()
    cantidad = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        min_value=Decimal("0.001"),
    )

    class Meta:
        model = AjusteInventario
        fields = (
            "id",
            "presentacion",
            "presentacion_sku",
            "producto_nombre",
            "formato_presentacion_nombre",
            "tipo",
            "tipo_display",
            "cantidad",
            "motivo",
            "creado_en",
            "creado_por",
            "creado_por_nombre",
            "movimiento_id",
        )
        read_only_fields = (
            "id",
            "presentacion_sku",
            "producto_nombre",
            "formato_presentacion_nombre",
            "tipo_display",
            "creado_en",
            "creado_por",
            "creado_por_nombre",
            "movimiento_id",
        )

    def validate_tipo(self, value):
        if value not in TIPOS_AJUSTE:
            raise serializers.ValidationError("El tipo de ajuste no es válido.")
        return value

    def validate_motivo(self, value):
        motivo = value.strip()
        if not motivo:
            raise serializers.ValidationError("El motivo es obligatorio.")
        return motivo

    def create(self, validated_data):
        request = self.context["request"]
        try:
            return registrar_ajuste(usuario=request.user, **validated_data)
        except DjangoValidationError as exc:
            if hasattr(exc, "message_dict"):
                detalles = exc.message_dict
            else:
                detalles = {"general": exc.messages}
            raise serializers.ValidationError(detalles) from exc

    def get_creado_por_nombre(self, obj):
        return _nombre_usuario(obj.creado_por)

    def get_movimiento_id(self, obj):
        movimientos = list(obj.movimiento.all())
        return movimientos[0].pk if movimientos else None
