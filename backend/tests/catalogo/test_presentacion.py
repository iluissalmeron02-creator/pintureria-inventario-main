from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from catalogo.models import Presentacion


@pytest.mark.django_db
def test_sku_es_unico(crear_presentacion, producto, formato, otro_formato):
    crear_presentacion(producto, formato, sku="SKU-001")

    with pytest.raises(IntegrityError), transaction.atomic():
        crear_presentacion(producto, otro_formato, sku="SKU-001")


@pytest.mark.django_db
def test_codigo_barras_es_unico(crear_presentacion, producto, formato, otro_formato):
    crear_presentacion(producto, formato, sku="SKU-001", codigo_barras="7591234567890")

    with pytest.raises(IntegrityError), transaction.atomic():
        crear_presentacion(producto, otro_formato, sku="SKU-002", codigo_barras="7591234567890")


@pytest.mark.django_db
def test_codigo_barras_es_opcional(crear_presentacion, producto, formato, otro_formato):
    crear_presentacion(producto, formato, sku="SKU-001")
    crear_presentacion(producto, otro_formato, sku="SKU-002")

    assert Presentacion.objects.filter(codigo_barras__isnull=True).count() == 2


@pytest.mark.django_db
def test_producto_y_formato_son_unicos(crear_presentacion, producto, formato):
    crear_presentacion(producto, formato, sku="SKU-001")

    with pytest.raises(IntegrityError), transaction.atomic():
        crear_presentacion(producto, formato, sku="SKU-002")


@pytest.mark.django_db
def test_valores_por_defecto(presentacion):
    assert presentacion.costo_promedio == Decimal("0.0000")
    assert presentacion.stock_minimo == Decimal("0.000")
    assert presentacion.activo is True
    assert presentacion.codigo_barras is None


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("precio_venta", Decimal("-0.01")),
        ("costo_promedio", Decimal("-0.0001")),
        ("stock_minimo", Decimal("-0.001")),
    ],
)
@pytest.mark.django_db
def test_rechaza_valores_negativos(campo, valor, usuario, producto, formato):
    presentacion = Presentacion(
        producto=producto,
        formato_presentacion=formato,
        sku="SKU-NEGATIVO",
        precio_venta=Decimal("10.00"),
        creado_por=usuario,
        actualizado_por=usuario,
    )
    setattr(presentacion, campo, valor)

    with pytest.raises(ValidationError):
        presentacion.full_clean()

    with pytest.raises(IntegrityError), transaction.atomic():
        presentacion.save()


@pytest.mark.django_db
def test_protege_el_producto(presentacion):
    with pytest.raises(ProtectedError):
        presentacion.producto.delete()


@pytest.mark.django_db
def test_protege_el_formato(presentacion):
    with pytest.raises(ProtectedError):
        presentacion.formato_presentacion.delete()


def test_no_tiene_stock_actual():
    campos = {campo.name for campo in Presentacion._meta.get_fields()}

    assert "stock_actual" not in campos


@pytest.mark.django_db
def test_devuelve_producto_formato_y_sku(presentacion):
    assert str(presentacion) == "Esmalte Sintético — Galón (SKU-001)"
