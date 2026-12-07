from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from catalogo.models import Presentacion
from comun.models import ModeloAuditable

PRECISION_MONETARIA = Decimal("0.01")


class Proveedor(ModeloAuditable):
    nombre = models.CharField(max_length=150, db_index=True)
    rif = models.CharField(max_length=20, unique=True)
    contacto_nombre = models.CharField(max_length=150, blank=True)
    telefono = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    condiciones_pago = models.TextField(blank=True)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "proveedor"
        verbose_name_plural = "proveedores"

    def __str__(self) -> str:
        return self.nombre


class Compra(ModeloAuditable):
    numero_factura_proveedor = models.CharField(max_length=50)
    fecha_documento = models.DateField()
    proveedor = models.ForeignKey(
        Proveedor,
        on_delete=models.PROTECT,
        related_name="compras",
    )
    confirmada_en = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-fecha_documento", "-id"]
        verbose_name = "compra"
        verbose_name_plural = "compras"
        indexes = [
            models.Index(fields=["fecha_documento"], name="compras_compra_fecha_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["proveedor", "numero_factura_proveedor"],
                name="compras_compra_proveedor_factura_unica",
            ),
        ]

    @property
    def esta_confirmada(self) -> bool:
        return self.confirmada_en is not None

    @property
    def total(self) -> Decimal:
        total = sum((detalle.subtotal for detalle in self.detalles.all()), Decimal("0"))
        return total.quantize(PRECISION_MONETARIA, rounding=ROUND_HALF_UP)

    def save(self, *args, **kwargs):
        if not self._state.adding and self.esta_confirmada:
            raise ValidationError("Una compra confirmada no se modifica.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.esta_confirmada:
            raise ValidationError("Una compra confirmada no se elimina.")
        super().delete(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.numero_factura_proveedor} — {self.proveedor}"


class DetalleCompra(ModeloAuditable):
    compra = models.ForeignKey(
        Compra,
        on_delete=models.CASCADE,
        related_name="detalles",
    )
    presentacion = models.ForeignKey(
        Presentacion,
        on_delete=models.PROTECT,
        related_name="detalles_compra",
    )
    cantidad = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
    )
    costo_unitario = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        validators=[MinValueValidator(Decimal("0"))],
    )

    class Meta:
        ordering = ["id"]
        verbose_name = "detalle de compra"
        verbose_name_plural = "detalles de compra"
        constraints = [
            models.UniqueConstraint(
                fields=["compra", "presentacion"],
                name="compras_detalle_compra_presentacion_unica",
            ),
            models.CheckConstraint(
                condition=models.Q(cantidad__gt=0),
                name="compras_detalle_cantidad_positiva",
            ),
            models.CheckConstraint(
                condition=models.Q(costo_unitario__gte=0),
                name="compras_detalle_costo_gte_0",
            ),
        ]

    @property
    def subtotal(self) -> Decimal:
        return (self.cantidad * self.costo_unitario).quantize(
            PRECISION_MONETARIA,
            rounding=ROUND_HALF_UP,
        )

    def _compra_esta_confirmada(self) -> bool:
        if self.compra_id is None:
            return False
        return Compra.objects.filter(
            pk=self.compra_id,
            confirmada_en__isnull=False,
        ).exists()

    def save(self, *args, **kwargs):
        if self._compra_esta_confirmada():
            raise ValidationError("Una compra confirmada no permite modificar sus detalles.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self._compra_esta_confirmada():
            raise ValidationError("Una compra confirmada no permite eliminar sus detalles.")
        super().delete(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.compra} — {self.presentacion} ({self.cantidad})"
