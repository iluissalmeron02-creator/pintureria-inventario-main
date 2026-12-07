from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class ModeloAuditable(models.Model):
    """Base abstracta con los campos de auditoría comunes del MVP."""

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        editable=False,
        related_name="%(app_label)s_%(class)s_creados",
    )
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        editable=False,
        related_name="%(app_label)s_%(class)s_actualizados",
    )

    class Meta:
        abstract = True


class Configuracion(ModeloAuditable):
    """Configuración general del sistema. Es una fila única con id 1."""

    id = models.SmallIntegerField(primary_key=True, default=1, editable=False)
    descuento_maximo_vendedor = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("5.00"),
        validators=[
            MinValueValidator(Decimal("0")),
            MaxValueValidator(Decimal("100")),
        ],
    )

    class Meta:
        verbose_name = "configuración"
        verbose_name_plural = "configuración"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(id=1),
                name="comun_configuracion_id_unico",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    descuento_maximo_vendedor__gte=0,
                    descuento_maximo_vendedor__lte=100,
                ),
                name="comun_configuracion_descuento_rango",
            ),
        ]

    def __str__(self) -> str:
        return "Configuración general"
