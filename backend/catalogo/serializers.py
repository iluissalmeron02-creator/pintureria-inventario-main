"""Serializers del catálogo."""

from rest_framework import serializers

from catalogo.models import (
    Acabado,
    Categoria,
    Color,
    FormatoPresentacion,
    Marca,
    Presentacion,
    Producto,
    UnidadMedida,
)
from usuarios.roles import puede_ver_costos


def _validar_unico(*, modelo, campo, valor, instancia, descripcion):
    """Valida un campo único e informa el estado del registro existente."""
    if valor in (None, ""):
        return valor

    consulta = modelo.objects.filter(**{campo: valor})
    if instancia is not None and instancia.pk is not None:
        consulta = consulta.exclude(pk=instancia.pk)

    existente = consulta.first()
    if existente is None:
        return valor

    estado = "activo" if existente.activo else "inactivo"
    mensaje = f"Ya existe {descripcion}; su estado es {estado}."
    if not existente.activo:
        mensaje += " Puedes reactivar el registro existente en lugar de crear uno nuevo."
    raise serializers.ValidationError(mensaje)


class NombreUnicoMixin:
    """Valida el nombre único informando si el registro está inactivo."""

    descripcion_nombre = "un registro con este nombre"

    def validate_nombre(self, value):
        return _validar_unico(
            modelo=self.Meta.model,
            campo="nombre",
            valor=value,
            instancia=self.instance,
            descripcion=self.descripcion_nombre,
        )


class CategoriaSerializer(NombreUnicoMixin, serializers.ModelSerializer):
    nombre = serializers.CharField(max_length=100)
    descripcion_nombre = "una categoría con este nombre"

    class Meta:
        model = Categoria
        fields = ("id", "nombre", "activo", "creado_en", "actualizado_en")
        read_only_fields = ("id", "creado_en", "actualizado_en")


class MarcaSerializer(NombreUnicoMixin, serializers.ModelSerializer):
    nombre = serializers.CharField(max_length=100)
    descripcion_nombre = "una marca con este nombre"

    class Meta:
        model = Marca
        fields = ("id", "nombre", "activo", "creado_en", "actualizado_en")
        read_only_fields = ("id", "creado_en", "actualizado_en")


class UnidadMedidaSerializer(NombreUnicoMixin, serializers.ModelSerializer):
    nombre = serializers.CharField(max_length=50)
    abreviatura = serializers.CharField(max_length=10)
    descripcion_nombre = "una unidad de medida con este nombre"

    class Meta:
        model = UnidadMedida
        fields = (
            "id",
            "nombre",
            "abreviatura",
            "activo",
            "creado_en",
            "actualizado_en",
        )
        read_only_fields = ("id", "creado_en", "actualizado_en")

    def validate_abreviatura(self, value):
        return _validar_unico(
            modelo=UnidadMedida,
            campo="abreviatura",
            valor=value,
            instancia=self.instance,
            descripcion="una unidad de medida con esta abreviatura",
        )


class ColorSerializer(NombreUnicoMixin, serializers.ModelSerializer):
    nombre = serializers.CharField(max_length=50)
    descripcion_nombre = "un color con este nombre"

    class Meta:
        model = Color
        fields = ("id", "nombre", "activo", "creado_en", "actualizado_en")
        read_only_fields = ("id", "creado_en", "actualizado_en")


class AcabadoSerializer(NombreUnicoMixin, serializers.ModelSerializer):
    nombre = serializers.CharField(max_length=50)
    descripcion_nombre = "un acabado con este nombre"

    class Meta:
        model = Acabado
        fields = ("id", "nombre", "activo", "creado_en", "actualizado_en")
        read_only_fields = ("id", "creado_en", "actualizado_en")


class FormatoPresentacionSerializer(NombreUnicoMixin, serializers.ModelSerializer):
    nombre = serializers.CharField(max_length=50)
    unidad_medida_nombre = serializers.CharField(source="unidad_medida.nombre", read_only=True)
    descripcion_nombre = "un formato de presentación con este nombre"

    class Meta:
        model = FormatoPresentacion
        fields = (
            "id",
            "nombre",
            "unidad_medida",
            "unidad_medida_nombre",
            "contenido",
            "activo",
            "creado_en",
            "actualizado_en",
        )
        read_only_fields = ("id", "unidad_medida_nombre", "creado_en", "actualizado_en")


def _validar_relacion_activa(valor, campo: str, mensaje: str):
    if valor is not None and not valor.activo:
        raise serializers.ValidationError({campo: mensaje})
    return valor


class ProductoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source="categoria.nombre", read_only=True)
    marca_nombre = serializers.CharField(source="marca.nombre", read_only=True)
    color_nombre = serializers.CharField(source="color.nombre", read_only=True)
    acabado_nombre = serializers.CharField(source="acabado.nombre", read_only=True)

    class Meta:
        model = Producto
        fields = (
            "id",
            "nombre",
            "categoria",
            "categoria_nombre",
            "marca",
            "marca_nombre",
            "color",
            "color_nombre",
            "acabado",
            "acabado_nombre",
            "activo",
            "creado_en",
            "actualizado_en",
        )
        read_only_fields = (
            "id",
            "categoria_nombre",
            "marca_nombre",
            "color_nombre",
            "acabado_nombre",
            "creado_en",
            "actualizado_en",
        )

    def validate_categoria(self, value):
        return _validar_relacion_activa(
            value,
            "categoria",
            "La categoría está inactiva; selecciona una activa.",
        )

    def validate_marca(self, value):
        return _validar_relacion_activa(
            value,
            "marca",
            "La marca está inactiva; selecciona una activa.",
        )


class PresentacionSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="producto.nombre", read_only=True)
    categoria_nombre = serializers.CharField(source="producto.categoria.nombre", read_only=True)
    marca_nombre = serializers.CharField(source="producto.marca.nombre", read_only=True)
    formato_presentacion_nombre = serializers.CharField(
        source="formato_presentacion.nombre",
        read_only=True,
    )
    sku = serializers.CharField(max_length=50)
    codigo_barras = serializers.CharField(
        max_length=64,
        required=False,
        allow_null=True,
        allow_blank=True,
    )
    costo_promedio = serializers.DecimalField(
        max_digits=12,
        decimal_places=4,
        read_only=True,
    )
    existencia_actual = serializers.DecimalField(
        source="existencia_actual_anotada",
        max_digits=14,
        decimal_places=3,
        read_only=True,
    )
    bajo_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Presentacion
        fields = (
            "id",
            "producto",
            "producto_nombre",
            "categoria_nombre",
            "marca_nombre",
            "formato_presentacion",
            "formato_presentacion_nombre",
            "sku",
            "codigo_barras",
            "precio_venta",
            "costo_promedio",
            "stock_minimo",
            "existencia_actual",
            "bajo_stock",
            "activo",
            "creado_en",
            "actualizado_en",
        )
        read_only_fields = (
            "id",
            "producto_nombre",
            "categoria_nombre",
            "marca_nombre",
            "formato_presentacion_nombre",
            "costo_promedio",
            "existencia_actual",
            "bajo_stock",
            "creado_en",
            "actualizado_en",
        )
        validators = []

    def validate_producto(self, value):
        return _validar_relacion_activa(
            value,
            "producto",
            "El producto está inactivo; selecciona uno activo.",
        )

    def validate_formato_presentacion(self, value):
        return _validar_relacion_activa(
            value,
            "formato_presentacion",
            "El formato de presentación está inactivo; selecciona uno activo.",
        )

    def validate_sku(self, value):
        return _validar_unico(
            modelo=Presentacion,
            campo="sku",
            valor=value.strip(),
            instancia=self.instance,
            descripcion="una presentación con este SKU",
        )

    def validate_codigo_barras(self, value):
        if value is None:
            return None

        valor = value.strip()
        if not valor:
            return None

        return _validar_unico(
            modelo=Presentacion,
            campo="codigo_barras",
            valor=valor,
            instancia=self.instance,
            descripcion="una presentación con este código de barras",
        )

    def validate(self, attrs):
        producto = attrs.get("producto", getattr(self.instance, "producto", None))
        formato = attrs.get(
            "formato_presentacion",
            getattr(self.instance, "formato_presentacion", None),
        )

        if producto is not None and formato is not None:
            consulta = Presentacion.objects.filter(
                producto=producto,
                formato_presentacion=formato,
            )
            if self.instance is not None and self.instance.pk is not None:
                consulta = consulta.exclude(pk=self.instance.pk)

            existente = consulta.first()
            if existente is not None:
                estado = "activo" if existente.activo else "inactivo"
                mensaje = (
                    "Ya existe una presentación de este producto con este formato; "
                    f"su estado es {estado}."
                )
                if not existente.activo:
                    mensaje += (
                        " Puedes reactivar el registro existente en lugar de crear uno nuevo."
                    )
                raise serializers.ValidationError({"formato_presentacion": mensaje})

        return attrs

    def to_representation(self, instance):
        datos = super().to_representation(instance)
        mostrar_costos = self.context.get("puede_ver_costos")
        if mostrar_costos is None:
            request = self.context.get("request")
            mostrar_costos = puede_ver_costos(getattr(request, "user", None))
        if not mostrar_costos:
            datos.pop("costo_promedio", None)
        return datos
