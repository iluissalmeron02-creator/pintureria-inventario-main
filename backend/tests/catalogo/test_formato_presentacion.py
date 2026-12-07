from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from catalogo.models import FormatoPresentacion


def construir_formato(usuario, unidad, **datos):
    valores = {
        "nombre": "Cuarto",
        "unidad_medida": unidad,
        "contenido": Decimal("0.250"),
        "creado_por": usuario,
        "actualizado_por": usuario,
    }
    valores.update(datos)
    return FormatoPresentacion(**valores)


@pytest.mark.django_db
def test_crea_formato_y_devuelve_nombre(usuario, unidad):
    formato = construir_formato(usuario, unidad)
    formato.save()

    assert str(formato) == "Cuarto"


@pytest.mark.django_db
def test_activo_por_defecto(usuario, unidad):
    formato = construir_formato(usuario, unidad)

    assert formato.activo is True


@pytest.mark.django_db
def test_nombre_es_unico(usuario, unidad):
    construir_formato(usuario, unidad).save()

    with pytest.raises(IntegrityError), transaction.atomic():
        construir_formato(usuario, unidad).save()


@pytest.mark.parametrize("contenido", [Decimal("0"), Decimal("-1")])
@pytest.mark.django_db
def test_contenido_debe_ser_positivo(contenido, usuario, unidad):
    formato = construir_formato(usuario, unidad, contenido=contenido)

    with pytest.raises(ValidationError):
        formato.full_clean()

    with pytest.raises(IntegrityError), transaction.atomic():
        formato.save()


@pytest.mark.django_db
def test_protege_la_unidad_de_medida(usuario, unidad):
    construir_formato(usuario, unidad).save()

    with pytest.raises(ProtectedError):
        unidad.delete()
