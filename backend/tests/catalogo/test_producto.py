import pytest
from django.db.models import ProtectedError

from catalogo.models import Producto


@pytest.mark.django_db
def test_color_y_acabado_son_opcionales(producto):
    assert producto.color is None
    assert producto.acabado is None


@pytest.mark.django_db
def test_activo_por_defecto(producto):
    assert producto.activo is True


@pytest.mark.django_db
def test_permite_nombres_repetidos(usuario, categoria, marca):
    Producto.objects.create(
        nombre="Esmalte Sintético",
        categoria=categoria,
        marca=marca,
        creado_por=usuario,
        actualizado_por=usuario,
    )
    Producto.objects.create(
        nombre="Esmalte Sintético",
        categoria=categoria,
        marca=marca,
        creado_por=usuario,
        actualizado_por=usuario,
    )

    assert Producto.objects.filter(nombre="Esmalte Sintético").count() == 2


@pytest.mark.django_db
def test_devuelve_el_nombre(producto):
    assert str(producto) == "Esmalte Sintético"


@pytest.mark.parametrize("campo", ["categoria", "marca", "color", "acabado"])
@pytest.mark.django_db
def test_protege_los_catalogos_relacionados(campo, usuario, categoria, marca, color, acabado):
    producto = Producto.objects.create(
        nombre="Esmalte con color",
        categoria=categoria,
        marca=marca,
        color=color,
        acabado=acabado,
        creado_por=usuario,
        actualizado_por=usuario,
    )

    with pytest.raises(ProtectedError):
        getattr(producto, campo).delete()
