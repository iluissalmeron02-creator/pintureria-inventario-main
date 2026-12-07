from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from compras.services import agregar_detalle, confirmar_compra


@pytest.mark.django_db
def test_compra_confirmada_no_se_edita_ni_elimina(usuario, compra, presentacion):
    agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("1.000"),
        costo_unitario=Decimal("1.0000"),
        usuario=usuario,
    )
    confirmar_compra(compra=compra, usuario=usuario)
    compra.refresh_from_db()

    compra.numero_factura_proveedor = "FAC-OTRA"
    with pytest.raises(ValidationError):
        compra.save()

    with pytest.raises(ValidationError):
        compra.delete()


@pytest.mark.django_db
def test_detalle_de_compra_confirmada_no_se_edita_ni_elimina(usuario, compra, presentacion):
    detalle = agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("1.000"),
        costo_unitario=Decimal("1.0000"),
        usuario=usuario,
    )
    confirmar_compra(compra=compra, usuario=usuario)
    detalle.refresh_from_db()

    detalle.cantidad = Decimal("2.000")
    with pytest.raises(ValidationError):
        detalle.save()

    with pytest.raises(ValidationError):
        detalle.delete()
