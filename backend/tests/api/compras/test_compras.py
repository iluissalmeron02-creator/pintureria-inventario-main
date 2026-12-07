from decimal import Decimal

import pytest

RUTA_PROVEEDORES = "/api/proveedores/"
RUTA_COMPRAS = "/api/compras/"


@pytest.mark.django_db
def test_almacenista_gestiona_proveedores_y_vendedor_no(
    cliente_almacenista,
    cliente_vendedor,
):
    creado = cliente_almacenista.post(
        RUTA_PROVEEDORES,
        {
            "nombre": "Proveedor API",
            "rif": "J-12345678-9",
            "contacto_nombre": "Ana",
            "telefono": "0414-0000000",
            "email": "proveedor@colormax.local",
            "condiciones_pago": "Crédito 15 días",
        },
        format="json",
    )
    bloqueado = cliente_vendedor.get(RUTA_PROVEEDORES)

    assert creado.status_code == 201, creado.json()
    assert bloqueado.status_code in {403, 404}


@pytest.mark.django_db
def test_crea_y_confirma_compra_incrementa_stock(
    cliente_almacenista,
    usuario_almacenista,
    presentacion,
):
    proveedor = cliente_almacenista.post(
        RUTA_PROVEEDORES,
        {"nombre": "Proveedor Compra", "rif": "J-98765432-1"},
        format="json",
    )
    assert proveedor.status_code == 201, proveedor.json()

    creada = cliente_almacenista.post(
        RUTA_COMPRAS,
        {
            "proveedor": proveedor.json()["id"],
            "numero_factura_proveedor": "FAC-API-001",
            "fecha_documento": "2026-12-03",
            "lineas": [
                {
                    "presentacion": presentacion.pk,
                    "cantidad": "10.000",
                    "costo_unitario": "8.0000",
                }
            ],
        },
        format="json",
    )

    assert creada.status_code == 201, creada.json()
    datos = creada.json()
    assert datos["esta_confirmada"] is False
    assert datos["total"] == "80.00"

    confirmada = cliente_almacenista.post(
        f"{RUTA_COMPRAS}{datos['id']}/confirmar/",
        {},
        format="json",
    )

    assert confirmada.status_code == 200, confirmada.json()
    assert confirmada.json()["esta_confirmada"] is True

    presentacion.refresh_from_db()
    assert presentacion.existencia_actual == Decimal("10.000")
    assert presentacion.costo_promedio == Decimal("8.0000")
