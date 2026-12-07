from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Case, DecimalField, F, Q, When

from catalogo.models import Presentacion
from comun.models import ModeloAuditable

TIPOS_AJUSTE = ("ajuste_positivo", "ajuste_negativo", "merma")
TIPOS_ENTRADA = ("entrada_compra", "anulacion_venta", "ajuste_positivo")
TIPOS_MOVIMIENTO = (
    "entrada_compra",
    "salida_venta",
    "anulacion_venta",
    *TIPOS_AJUSTE,
)


def validar_motivo_no_vacio(valor: str) -> None:
    if not valor or not valor.strip():
        raise ValidationError("El motivo es obligatorio.")


class InmutableQuerySet(models.QuerySet):
    mensaje_inmutabilidad = "El registro es inmutable."

    def update(self, **kwargs):
        raise ValidationError(self.mensaje_inmutabilidad)

    def delete(self):
        raise ValidationError(self.mensaje_inmutabilidad)


class AjusteInventarioQuerySet(InmutableQuerySet):
    mensaje_inmutabilidad = (
        "Los ajustes de inventario no se modifican ni se eliminan; registra uno nuevo."
    )


class AjusteInventarioManager(models.Manager.from_queryset(AjusteInventarioQuerySet)):
    pass


class AjusteInventario(ModeloAuditable):
    class Tipo(models.TextChoices):
        AJUSTE_POSITIVO = "ajuste_positivo", "Ajuste positivo"
        AJUSTE_NEGATIVO = "ajuste_negativo", "Ajuste negativo"
        MERMA = "merma", "Merma"

    presentacion = models.ForeignKey(
        Presentacion,
        on_delete=models.PROTECT,
        related_name="ajustes_inventario",
    )
    tipo = models.CharField(max_length=20, choices=Tipo.choices, db_index=True)
    cantidad = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
    )
    motivo = models.TextField(validators=[validar_motivo_no_vacio])

    objects = AjusteInventarioManager()

    class Meta:
        ordering = ["-id"]
        verbose_name = "ajuste de inventario"
        verbose_name_plural = "ajustes de inventario"
        indexes = [
            models.Index(fields=["creado_en"], name="inventario_ajuste_creado_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(tipo__in=TIPOS_AJUSTE),
                name="inventario_ajuste_tipo_valido",
            ),
            models.CheckConstraint(
                condition=Q(cantidad__gt=0),
                name="inventario_ajuste_cantidad_positiva",
            ),
            models.CheckConstraint(
                condition=Q(motivo__regex=r"\S"),
                name="inventario_ajuste_motivo_no_vacio",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Los ajustes de inventario no se modifican; registra uno nuevo.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Los ajustes de inventario no se eliminan; registra uno nuevo.")

    def __str__(self) -> str:
        return f"{self.presentacion} — {self.get_tipo_display()} ({self.cantidad})"


class MovimientoInventarioQuerySet(InmutableQuerySet):
    mensaje_inmutabilidad = "El Kardex es inmutable: no se edita ni se elimina."


class MovimientoInventarioManager(models.Manager.from_queryset(MovimientoInventarioQuerySet)):
    pass


class MovimientoInventario(models.Model):
    class Tipo(models.TextChoices):
        ENTRADA_COMPRA = "entrada_compra", "Entrada por compra"
        SALIDA_VENTA = "salida_venta", "Salida por venta"
        ANULACION_VENTA = "anulacion_venta", "Anulación de venta"
        AJUSTE_POSITIVO = "ajuste_positivo", "Ajuste positivo"
        AJUSTE_NEGATIVO = "ajuste_negativo", "Ajuste negativo"
        MERMA = "merma", "Merma"

    presentacion = models.ForeignKey(
        Presentacion,
        on_delete=models.PROTECT,
        related_name="movimientos",
    )
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    cantidad = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
    )
    saldo_anterior = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0"))],
    )
    saldo_resultante = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0"))],
    )
    creado_en = models.DateTimeField(auto_now_add=True, db_index=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        editable=False,
        related_name="movimientos_inventario_creados",
    )
    detalle_compra = models.ForeignKey(
        "compras.DetalleCompra",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="movimiento",
    )
    detalle_venta = models.ForeignKey(
        "ventas.DetalleVenta",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="movimiento",
    )
    ajuste_inventario = models.ForeignKey(
        AjusteInventario,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="movimiento",
    )

    objects = MovimientoInventarioManager()

    class Meta:
        ordering = ["id"]
        verbose_name = "movimiento de inventario"
        verbose_name_plural = "movimientos de inventario"
        indexes = [
            models.Index(
                fields=["presentacion", "id"],
                name="inventario_mov_pres_id_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(tipo__in=TIPOS_MOVIMIENTO),
                name="inventario_movimiento_tipo_valido",
            ),
            models.CheckConstraint(
                condition=Q(cantidad__gt=0),
                name="inventario_movimiento_cantidad_positiva",
            ),
            models.CheckConstraint(
                condition=Q(saldo_anterior__gte=0),
                name="inventario_movimiento_saldo_anterior_gte_0",
            ),
            models.CheckConstraint(
                condition=Q(saldo_resultante__gte=0),
                name="inventario_movimiento_saldo_resultante_gte_0",
            ),
            models.CheckConstraint(
                condition=Q(
                    saldo_resultante=F("saldo_anterior")
                    + Case(
                        When(tipo__in=TIPOS_ENTRADA, then=F("cantidad")),
                        default=-F("cantidad"),
                        output_field=DecimalField(max_digits=14, decimal_places=3),
                    )
                ),
                name="inventario_movimiento_saldo_consistente",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        tipo="entrada_compra",
                        detalle_compra__isnull=False,
                        detalle_venta__isnull=True,
                        ajuste_inventario__isnull=True,
                    )
                    | Q(
                        tipo__in=("salida_venta", "anulacion_venta"),
                        detalle_venta__isnull=False,
                        detalle_compra__isnull=True,
                        ajuste_inventario__isnull=True,
                    )
                    | Q(
                        tipo__in=TIPOS_AJUSTE,
                        ajuste_inventario__isnull=False,
                        detalle_compra__isnull=True,
                        detalle_venta__isnull=True,
                    )
                ),
                name="inventario_movimiento_origen_valido",
            ),
            models.UniqueConstraint(
                fields=["detalle_compra"],
                condition=Q(detalle_compra__isnull=False),
                name="inventario_movimiento_compra_unico",
            ),
            models.UniqueConstraint(
                fields=["detalle_venta", "tipo"],
                condition=Q(detalle_venta__isnull=False),
                name="inventario_movimiento_venta_tipo_unico",
            ),
            models.UniqueConstraint(
                fields=["ajuste_inventario"],
                condition=Q(ajuste_inventario__isnull=False),
                name="inventario_movimiento_ajuste_unico",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("El Kardex es inmutable: no se edita.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("El Kardex es inmutable: no se elimina.")

    def __str__(self) -> str:
        return (
            f"{self.creado_en:%Y-%m-%d %H:%M} — {self.presentacion} — "
            f"{self.get_tipo_display()} ({self.cantidad})"
        )
