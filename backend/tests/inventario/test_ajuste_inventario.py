from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from inventario.models import TIPOS_AJUSTE, AjusteInventario


def construir_ajuste(usuario, presentacion, **datos):
    valores = {
        "presentacion": presentacion,
        "tipo": AjusteInventario.Tipo.AJUSTE_POSITIVO,
        "cantidad": Decimal("1.000"),
        "motivo": "Conteo físico",
        "creado_por": usuario,
        "actualizado_por": usuario,
    }
    valores.update(datos)
    return AjusteInventario(**valores)


@pytest.mark.django_db
def test_crea_y_devuelve_texto(usuario, presentacion):
    ajuste = construir_ajuste(usuario, presentacion)
    ajuste.save()

    assert "Ajuste positivo" in str(ajuste)
    assert "1.000" in str(ajuste)


@pytest.mark.django_db
def test_tipo_valido(usuario, presentacion):
    assert set(TIPOS_AJUSTE) == {"ajuste_positivo", "ajuste_negativo", "merma"}

    for tipo in TIPOS_AJUSTE:
        ajuste = construir_ajuste(usuario, presentacion, tipo=tipo)
        ajuste.save()
        assert ajuste.tipo == tipo


@pytest.mark.django_db
def test_tipo_invalido_falla(usuario, presentacion):
    with pytest.raises(IntegrityError), transaction.atomic():
        construir_ajuste(usuario, presentacion, tipo="otro_tipo").save()


@pytest.mark.parametrize("cantidad", [Decimal("0"), Decimal("-1")])
@pytest.mark.django_db
def test_cantidad_debe_ser_positiva(cantidad, usuario, presentacion):
    ajuste = construir_ajuste(usuario, presentacion, cantidad=cantidad)

    with pytest.raises(ValidationError):
        ajuste.full_clean()

    with pytest.raises(IntegrityError), transaction.atomic():
        ajuste.save()


@pytest.mark.django_db
def test_motivo_no_puede_estar_vacio(usuario, presentacion):
    ajuste = construir_ajuste(usuario, presentacion, motivo="   ")

    with pytest.raises(ValidationError):
        ajuste.full_clean()

    with pytest.raises(IntegrityError), transaction.atomic():
        ajuste.save()


@pytest.mark.django_db
def test_protege_la_presentacion(usuario, presentacion):
    construir_ajuste(usuario, presentacion).save()

    with pytest.raises(ProtectedError):
        presentacion.delete()
