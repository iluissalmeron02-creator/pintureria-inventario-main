from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from comun.models import ModeloAuditable


class Categoria(ModeloAuditable):
    nombre = models.CharField(max_length=100, unique=True)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "categoría"
        verbose_name_plural = "categorías"

    def __str__(self) -> str:
        return self.nombre


class Marca(ModeloAuditable):
    nombre = models.CharField(max_length=100, unique=True)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "marca"
        verbose_name_plural = "marcas"

    def __str__(self) -> str:
        return self.nombre


class UnidadMedida(ModeloAuditable):
    nombre = models.CharField(max_length=50, unique=True)
    abreviatura = models.CharField(max_length=10, unique=True)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "unidad de medida"
        verbose_name_plural = "unidades de medida"

    def __str__(self) -> str:
        return self.nombre


class Color(ModeloAuditable):
    nombre = models.CharField(max_length=50, unique=True)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "color"
        verbose_name_plural = "colores"

    def __str__(self) -> str:
        return self.nombre


class Acabado(ModeloAuditable):
    nombre = models.CharField(max_length=50, unique=True)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "acabado"
        verbose_name_plural = "acabados"

    def __str__(self) -> str:
        return self.nombre


class FormatoPresentacion(ModeloAuditable):
    nombre = models.CharField(max_length=50, unique=True)
    unidad_medida = models.ForeignKey(UnidadMedida, on_delete=models.PROTECT)
    contenido = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
    )
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "formato de presentación"
        verbose_name_plural = "formatos de presentación"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(contenido__gt=0),
                name="catalogo_formato_contenido_positivo",
            ),
        ]

    def __str__(self) -> str:
        return self.nombre


class Producto(ModeloAuditable):
    nombre = models.CharField(max_length=150, db_index=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT)
    marca = models.ForeignKey(Marca, on_delete=models.PROTECT)
    color = models.ForeignKey(Color, null=True, blank=True, on_delete=models.PROTECT)
    acabado = models.ForeignKey(Acabado, null=True, blank=True, on_delete=models.PROTECT)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "producto"
        verbose_name_plural = "productos"

    def __str__(self) -> str:
        return self.nombre


class Presentacion(ModeloAuditable):
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    formato_presentacion = models.ForeignKey(FormatoPresentacion, on_delete=models.PROTECT)
    sku = models.CharField(max_length=50, unique=True)
    codigo_barras = models.CharField(max_length=64, unique=True, null=True, blank=True)
    precio_venta = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
    )
    costo_promedio = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
    )
    stock_minimo = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
    )
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["producto__nombre", "formato_presentacion__nombre"]
        verbose_name = "presentación"
        verbose_name_plural = "presentaciones"
        constraints = [
            models.UniqueConstraint(
                fields=["producto", "formato_presentacion"],
                name="catalogo_presentacion_producto_formato_unico",
            ),
            models.CheckConstraint(
                condition=models.Q(precio_venta__gte=0),
                name="catalogo_presentacion_precio_gte_0",
            ),
            models.CheckConstraint(
                condition=models.Q(costo_promedio__gte=0),
                name="catalogo_presentacion_costo_gte_0",
            ),
            models.CheckConstraint(
                condition=models.Q(stock_minimo__gte=0),
                name="catalogo_presentacion_stock_min_gte_0",
            ),
        ]

    @property
    def existencia_actual(self) -> Decimal:
        if self.pk is None:
            return Decimal("0")

        saldo = self.movimientos.order_by("-id").values_list("saldo_resultante", flat=True).first()
        return saldo if saldo is not None else Decimal("0")

    def __str__(self) -> str:
        return f"{self.producto} — {self.formato_presentacion} ({self.sku})"
