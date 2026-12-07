import uuid as uuid_lib
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import connection, models

from catalogo.models import Presentacion
from comun.models import ModeloAuditable

PRECISION_MONETARIA = Decimal("0.01")


class MetodoPago(ModeloAuditable):
    nombre = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "método de pago"
        verbose_name_plural = "métodos de pago"

    def __str__(self) -> str:
        return self.nombre


class TasaCambio(ModeloAuditable):
    fecha = models.DateField(unique=True)
    valor = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        validators=[MinValueValidator(Decimal("0.000001"))],
    )

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "tasa de cambio"
        verbose_name_plural = "tasas de cambio"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(valor__gt=0),
                name="ventas_tasa_cambio_valor_positivo",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.fecha} — {self.valor}"


class Venta(ModeloAuditable):
    numero = models.BigIntegerField(unique=True, editable=False)
    uuid = models.UUIDField(default=uuid_lib.uuid4, unique=True, editable=False)
    metodo_pago = models.ForeignKey(
        MetodoPago,
        on_delete=models.PROTECT,
        related_name="ventas",
    )
    tasa_cambio = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        validators=[MinValueValidator(Decimal("0.000001"))],
    )
    descuento_porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0"),
        validators=[
            MinValueValidator(Decimal("0")),
            MaxValueValidator(Decimal("100")),
        ],
    )
    anulada_en = models.DateTimeField(null=True, blank=True, db_index=True)
    motivo_anulacion = models.TextField(null=True, blank=True)
    anulada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="ventas_anuladas",
    )

    class Meta:
        ordering = ["-numero"]
        verbose_name = "venta"
        verbose_name_plural = "ventas"
        indexes = [
            models.Index(fields=["creado_en"], name="ventas_venta_creado_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(tasa_cambio__gt=0),
                name="ventas_venta_tasa_positiva",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    descuento_porcentaje__gte=0,
                    descuento_porcentaje__lte=100,
                ),
                name="ventas_venta_descuento_rango",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        anulada_en__isnull=True,
                        motivo_anulacion__isnull=True,
                        anulada_por__isnull=True,
                    )
                    | (
                        models.Q(
                            anulada_en__isnull=False,
                            anulada_por__isnull=False,
                            motivo_anulacion__isnull=False,
                            motivo_anulacion__regex=r"\S",
                        )
                    )
                ),
                name="ventas_venta_anulacion_consistente",
            ),
        ]

    @property
    def subtotal(self) -> Decimal:
        if self.pk is None:
            return Decimal("0.00")
        total = sum((detalle.subtotal for detalle in self.detalles.all()), Decimal("0"))
        return total.quantize(PRECISION_MONETARIA, rounding=ROUND_HALF_UP)

    @property
    def descuento_monto(self) -> Decimal:
        descuento = self.descuento_porcentaje or Decimal("0")
        monto = self.subtotal * descuento / Decimal("100")
        return monto.quantize(PRECISION_MONETARIA, rounding=ROUND_HALF_UP)

    @property
    def total_usd(self) -> Decimal:
        total = self.subtotal - self.descuento_monto
        return total.quantize(PRECISION_MONETARIA, rounding=ROUND_HALF_UP)

    @property
    def total_ves(self) -> Decimal:
        total = self.total_usd * self.tasa_cambio
        return total.quantize(PRECISION_MONETARIA, rounding=ROUND_HALF_UP)

    @property
    def esta_anulada(self) -> bool:
        return self.anulada_en is not None

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Una venta registrada no se modifica; anúlala si corresponde.")

        if self.numero is None:
            with connection.cursor() as cursor:
                cursor.execute("SELECT nextval('ventas_venta_numero_seq')")
                self.numero = cursor.fetchone()[0]

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Una venta no se elimina; debe anularse.")

    def __str__(self) -> str:
        numero = self.numero if self.numero is not None else "sin número"
        return f"Venta {numero}"


class DetalleVenta(ModeloAuditable):
    venta = models.ForeignKey(
        Venta,
        on_delete=models.CASCADE,
        related_name="detalles",
    )
    presentacion = models.ForeignKey(
        Presentacion,
        on_delete=models.PROTECT,
        related_name="detalles_venta",
    )
    cantidad = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
    )
    precio_unitario = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
    )

    class Meta:
        ordering = ["id"]
        verbose_name = "detalle de venta"
        verbose_name_plural = "detalles de venta"
        constraints = [
            models.UniqueConstraint(
                fields=["venta", "presentacion"],
                name="ventas_detalle_venta_presentacion_unica",
            ),
            models.CheckConstraint(
                condition=models.Q(cantidad__gt=0),
                name="ventas_detalle_cantidad_positiva",
            ),
            models.CheckConstraint(
                condition=models.Q(precio_unitario__gte=0),
                name="ventas_detalle_precio_gte_0",
            ),
        ]

    @property
    def subtotal(self) -> Decimal:
        return (self.cantidad * self.precio_unitario).quantize(
            PRECISION_MONETARIA,
            rounding=ROUND_HALF_UP,
        )

    def _venta_tiene_movimientos(self) -> bool:
        if self.venta_id is None:
            return False

        from inventario.models import MovimientoInventario

        return MovimientoInventario.objects.filter(detalle_venta__venta_id=self.venta_id).exists()

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Un detalle de venta registrado no se modifica.")

        if self._venta_tiene_movimientos():
            raise ValidationError(
                "No se pueden agregar detalles a una venta que ya tiene movimientos de Kardex."
            )

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Un detalle de venta no se elimina.")

    def __str__(self) -> str:
        return f"{self.venta} — {self.presentacion} ({self.cantidad})"
