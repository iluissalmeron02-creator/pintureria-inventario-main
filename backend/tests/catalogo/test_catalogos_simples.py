import pytest
from django.db import IntegrityError, transaction

from catalogo.models import Acabado, Categoria, Color, Marca, UnidadMedida

CATALOGOS_SIMPLES = [Categoria, Marca, Color, Acabado]


@pytest.mark.parametrize("modelo", CATALOGOS_SIMPLES)
@pytest.mark.django_db
def test_crea_y_devuelve_el_nombre(modelo, usuario):
    registro = modelo.objects.create(
        nombre="Prueba",
        creado_por=usuario,
        actualizado_por=usuario,
    )

    assert str(registro) == "Prueba"


@pytest.mark.parametrize("modelo", CATALOGOS_SIMPLES)
@pytest.mark.django_db
def test_activo_por_defecto(modelo, usuario):
    registro = modelo.objects.create(
        nombre="Prueba",
        creado_por=usuario,
        actualizado_por=usuario,
    )

    assert registro.activo is True


@pytest.mark.parametrize("modelo", CATALOGOS_SIMPLES)
@pytest.mark.django_db
def test_nombre_es_unico(modelo, usuario):
    modelo.objects.create(nombre="Repetido", creado_por=usuario, actualizado_por=usuario)

    with pytest.raises(IntegrityError), transaction.atomic():
        modelo.objects.create(nombre="Repetido", creado_por=usuario, actualizado_por=usuario)


@pytest.mark.parametrize("modelo", CATALOGOS_SIMPLES)
@pytest.mark.django_db
def test_ordena_por_nombre(modelo, usuario):
    modelo.objects.create(nombre="Zeta", creado_por=usuario, actualizado_por=usuario)
    modelo.objects.create(nombre="Alfa", creado_por=usuario, actualizado_por=usuario)

    assert list(modelo.objects.values_list("nombre", flat=True)) == ["Alfa", "Zeta"]


@pytest.mark.django_db
def test_unidad_medida_abreviatura_es_unica(usuario):
    UnidadMedida.objects.create(
        nombre="Galón",
        abreviatura="gal",
        creado_por=usuario,
        actualizado_por=usuario,
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        UnidadMedida.objects.create(
            nombre="Galon",
            abreviatura="gal",
            creado_por=usuario,
            actualizado_por=usuario,
        )


@pytest.mark.django_db
def test_unidad_medida_nombre_es_unico(usuario):
    UnidadMedida.objects.create(
        nombre="Galón",
        abreviatura="gal",
        creado_por=usuario,
        actualizado_por=usuario,
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        UnidadMedida.objects.create(
            nombre="Galón",
            abreviatura="gl",
            creado_por=usuario,
            actualizado_por=usuario,
        )
