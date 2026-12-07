from datetime import date
from decimal import Decimal

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from compras.models import Compra, DetalleCompra, Proveedor
from inventario.models import MovimientoInventario
from inventario.services import registrar_ajuste
from tests.ventas.helpers import crear_detalle_modelo, crear_venta_modelo
from ventas.models import MetodoPago

RUTA = "/api/inventario/movimientos/"


@pytest.mark.django_db
def test_permisos_kardex(
    cliente_administrador,
    cliente_almacenista,
    cliente_vendedor,
    cliente_sin_rol,
):
    assert cliente_administrador.get(RUTA).status_code == 200
    assert cliente_almacenista.get(RUTA).status_code == 200
    assert cliente_vendedor.get(RUTA).status_code == 403
    assert cliente_sin_rol.get(RUTA).status_code == 403


@pytest.mark.django_db
def test_muestra_movimiento_de_ajuste_y_no_permite_escritura(
    cliente_administrador,
    usuario_administrador,
    presentacion,
):
    ajuste = registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad="4",
        motivo="Conteo físico",
        usuario=usuario_administrador,
    )

    respuesta = cliente_administrador.get(RUTA)
    datos = respuesta.json()["results"][0]

    assert respuesta.status_code == 200
    assert datos["signo"] == 1
    assert datos["saldo_resultante"] == "4.000"
    assert datos["origen"] == {
        "tipo": "ajuste",
        "id": ajuste.pk,
        "referencia": f"Ajuste {ajuste.pk}",
        "motivo": "Conteo físico",
    }

    for respuesta in (
        cliente_administrador.post(RUTA, {}, format="json"),
        cliente_administrador.patch(f"{RUTA}{datos['id']}/", {}, format="json"),
        cliente_administrador.delete(f"{RUTA}{datos['id']}/"),
    ):
        assert respuesta.status_code == 405
        assert respuesta.json()["error"]["codigo"] == "metodo_no_permitido"


@pytest.mark.django_db
def test_origenes_de_compra_venta_anulacion_y_respaldo_de_factura(
    cliente_administrador,
    usuario_administrador,
    presentacion,
):
    proveedor = Proveedor.objects.create(
        nombre="Proveedor de prueba",
        rif="J-11111111-1",
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )
    compra = Compra.objects.create(
        numero_factura_proveedor="",
        fecha_documento=date(2026, 12, 1),
        proveedor=proveedor,
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )
    detalle_compra = DetalleCompra.objects.create(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("2"),
        costo_unitario=Decimal("8"),
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )
    compra_movimiento = MovimientoInventario.objects.create(
        presentacion=presentacion,
        tipo="entrada_compra",
        cantidad=Decimal("2"),
        saldo_anterior=Decimal("0"),
        saldo_resultante=Decimal("2"),
        detalle_compra=detalle_compra,
        creado_por=usuario_administrador,
    )

    metodo_pago = MetodoPago.objects.create(
        nombre="Efectivo para test",
        creado_por=usuario_administrador,
        actualizado_por=usuario_administrador,
    )
    venta = crear_venta_modelo(usuario_administrador, metodo_pago)
    detalle_venta = crear_detalle_modelo(
        venta,
        presentacion,
        usuario_administrador,
        cantidad=Decimal("1"),
    )
    venta_movimiento = MovimientoInventario.objects.create(
        presentacion=presentacion,
        tipo="salida_venta",
        cantidad=Decimal("1"),
        saldo_anterior=Decimal("2"),
        saldo_resultante=Decimal("1"),
        detalle_venta=detalle_venta,
        creado_por=usuario_administrador,
    )
    anulacion_movimiento = MovimientoInventario.objects.create(
        presentacion=presentacion,
        tipo="anulacion_venta",
        cantidad=Decimal("1"),
        saldo_anterior=Decimal("1"),
        saldo_resultante=Decimal("2"),
        detalle_venta=detalle_venta,
        creado_por=usuario_administrador,
    )

    respuesta = cliente_administrador.get(RUTA)
    assert respuesta.status_code == 200
    origenes = {
        movimiento["id"]: movimiento["origen"] for movimiento in respuesta.json()["results"]
    }
    assert origenes[compra_movimiento.pk] == {
        "tipo": "compra",
        "id": compra.pk,
        "referencia": f"Compra {compra.pk}",
        "motivo": None,
    }
    for movimiento in (venta_movimiento, anulacion_movimiento):
        assert origenes[movimiento.pk] == {
            "tipo": "venta",
            "id": venta.pk,
            "referencia": f"Venta {venta.numero}",
            "motivo": None,
        }


@pytest.mark.parametrize(
    ("parametro", "valor"),
    [
        ("tipo", "otro"),
        ("presentacion", "abc"),
        ("fecha_desde", "ayer"),
        ("fecha_desde", "20261203"),
        ("fecha_desde", "2026-12-03"),
    ],
)
@pytest.mark.django_db
def test_filtros_invalidos_de_kardex_devuelven_validacion(
    parametro,
    valor,
    cliente_administrador,
):
    params = {parametro: valor}
    if parametro == "fecha_desde" and valor == "2026-12-03":
        params["fecha_hasta"] = "2026-12-02"
    respuesta = cliente_administrador.get(RUTA, params)
    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert respuesta.json()["error"]["detalles"]


@pytest.mark.django_db
def test_usuario_anonimo_no_consulta_kardex():
    respuesta = APIClient().get(RUTA)
    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["codigo"] == "no_autenticado"


@pytest.mark.django_db
def test_listado_de_movimientos_no_agrega_consultas_por_registro(
    cliente_administrador,
    usuario_administrador,
    presentacion,
):
    def crear_movimientos(cantidad):
        for indice in range(cantidad):
            registrar_ajuste(
                presentacion=presentacion,
                tipo="ajuste_positivo",
                cantidad="1",
                motivo=f"Conteo {indice}",
                usuario=usuario_administrador,
            )

    def contar_consultas():
        with CaptureQueriesContext(connection) as consultas:
            respuesta = cliente_administrador.get(RUTA)
            assert respuesta.status_code == 200
        return len(consultas)

    crear_movimientos(3)
    consultas_tres = contar_consultas()
    crear_movimientos(7)
    consultas_diez = contar_consultas()

    assert consultas_diez == consultas_tres
