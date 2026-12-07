from decimal import Decimal

import pytest
from django.utils import timezone

from inventario.services import registrar_ajuste
from ventas.models import MetodoPago, TasaCambio

RUTA = "/api/ventas/"


@pytest.fixture
def metodo_pago(usuario_administrador):
    return MetodoPago.objects.create(
        nombre="Efectivo USD",
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )


@pytest.fixture
def tasa_hoy(usuario_administrador):
    return TasaCambio.objects.create(
        fecha=timezone.localdate(),
        valor=Decimal("36.500000"),
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )


@pytest.mark.django_db
def test_administrador_y_vendedor_pueden_ver_metodos(
    cliente_administrador,
    cliente_vendedor,
    metodo_pago,
):
    administrador = cliente_administrador.get(f"{RUTA}metodos-pago/")
    vendedor = cliente_vendedor.get(f"{RUTA}metodos-pago/")

    assert administrador.status_code == 200, administrador.json()
    assert vendedor.status_code == 200
    assert administrador.json()[0]["nombre"] == "Efectivo USD"


@pytest.mark.django_db
def test_almacenista_no_registra_ventas(cliente_almacenista, metodo_pago, tasa_hoy):
    respuesta = cliente_almacenista.post(
        RUTA,
        {"metodo_pago": metodo_pago.pk, "lineas": []},
        format="json",
    )

    assert respuesta.status_code in {403, 400}


@pytest.mark.django_db
def test_registra_venta_y_devuelve_totales(
    cliente_vendedor,
    usuario_administrador,
    usuario_vendedor,
    metodo_pago,
    tasa_hoy,
    presentacion,
):
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad=Decimal("10.000"),
        motivo="Stock inicial",
        usuario=usuario_administrador,
    )

    respuesta = cliente_vendedor.post(
        RUTA,
        {
            "metodo_pago": metodo_pago.pk,
            "descuento_porcentaje": "5.00",
            "lineas": [{"presentacion": presentacion.pk, "cantidad": "2.000"}],
        },
        format="json",
    )

    assert respuesta.status_code == 201, respuesta.json()
    datos = respuesta.json()
    assert datos["numero"] > 0
    assert datos["uuid"]
    assert datos["total_usd"] == "19.00"
    assert datos["total_ves"] == "693.50"
    assert datos["detalles"][0]["cantidad"] == "2.000"
