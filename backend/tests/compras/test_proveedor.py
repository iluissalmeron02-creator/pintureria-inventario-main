import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from compras.models import Proveedor


@pytest.mark.django_db
def test_crea_y_devuelve_texto(proveedor):
    assert str(proveedor) == "Pinturas Andinas"
    assert proveedor.activo is True


@pytest.mark.django_db
def test_rif_es_unico(usuario, proveedor):
    with pytest.raises(IntegrityError), transaction.atomic():
        Proveedor.objects.create(
            nombre="Proveedor duplicado",
            rif=proveedor.rif,
            creado_por=usuario,
            actualizado_por=usuario,
        )


@pytest.mark.django_db
def test_la_auditoria_es_obligatoria():
    with pytest.raises(IntegrityError), transaction.atomic():
        Proveedor.objects.create(nombre="Sin auditoría", rif="J-00000000-0")


@pytest.mark.django_db
def test_no_se_elimina_si_tiene_compras(proveedor, compra):
    with pytest.raises(ProtectedError):
        proveedor.delete()
