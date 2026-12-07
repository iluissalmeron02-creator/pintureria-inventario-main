from decimal import Decimal

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from inventario.models import AjusteInventario, MovimientoInventario
from inventario.services import registrar_ajuste

RUTA = "/api/inventario/ajustes/"


@pytest.mark.parametrize("cliente", ["cliente_administrador", "cliente_almacenista"])
@pytest.mark.django_db
def test_crear_ajuste_actualiza_stock_y_devuelve_origen(
    cliente,
    request,
    usuario_administrador,
    presentacion,
):
    api = request.getfixturevalue(cliente)
    respuesta = api.post(
        RUTA,
        {
            "presentacion": presentacion.pk,
            "tipo": "ajuste_positivo",
            "cantidad": "3.000",
            "motivo": "Conteo físico",
        },
        format="json",
    )

    assert respuesta.status_code == 201, respuesta.json()
    datos = respuesta.json()
    ajuste = AjusteInventario.objects.get(pk=datos["id"])
    movimiento = MovimientoInventario.objects.get(ajuste_inventario=ajuste)
    presentacion.refresh_from_db()

    assert datos["presentacion_sku"] == presentacion.sku
    assert datos["creado_por"] == api.handler._force_user.pk
    assert datos["movimiento_id"] == movimiento.pk
    assert ajuste.motivo == "Conteo físico"
    assert movimiento.saldo_resultante == Decimal("3.000")
    assert presentacion.costo_promedio == Decimal("0.0000")
    assert presentacion.existencia_actual == Decimal("3.000")


@pytest.mark.parametrize(
    ("tipo", "cantidad", "motivo"),
    [
        ("ajuste_positivo", "0", "Conteo"),
        ("ajuste_positivo", "-1", "Conteo"),
        ("ajuste_negativo", "1", " "),
        ("entrada_compra", "1", "Conteo"),
        ("salida_venta", "1", "Conteo"),
        ("anulacion_venta", "1", "Conteo"),
    ],
)
@pytest.mark.django_db
def test_rechaza_datos_ajuste_invalidos(
    tipo,
    cantidad,
    motivo,
    cliente_administrador,
    presentacion,
):
    respuesta = cliente_administrador.post(
        RUTA,
        {
            "presentacion": presentacion.pk,
            "tipo": tipo,
            "cantidad": cantidad,
            "motivo": motivo,
        },
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert AjusteInventario.objects.count() == 0
    assert MovimientoInventario.objects.count() == 0


@pytest.mark.django_db
def test_detalles_de_validacion_siempre_son_listas(cliente_administrador, presentacion):
    respuesta = cliente_administrador.post(
        RUTA,
        {
            "presentacion": presentacion.pk,
            "tipo": "invalido",
            "cantidad": "1",
            "motivo": "Conteo",
        },
        format="json",
    )

    assert respuesta.status_code == 400
    assert isinstance(respuesta.json()["error"]["detalles"]["tipo"], list)


@pytest.mark.django_db
def test_ajuste_negativo_insuficiente_no_deja_registros(
    cliente_administrador,
    usuario_administrador,
    presentacion,
):
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad="2",
        motivo="Stock inicial",
        usuario=usuario_administrador,
    )

    respuesta = cliente_administrador.post(
        RUTA,
        {
            "presentacion": presentacion.pk,
            "tipo": "merma",
            "cantidad": "3",
            "motivo": "Envase derramado",
        },
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["detalles"]["cantidad"] == [
        "El ajuste dejaría la existencia en negativo."
    ]
    assert AjusteInventario.objects.count() == 1
    assert MovimientoInventario.objects.count() == 1
    assert presentacion.existencia_actual == Decimal("2.000")


@pytest.mark.parametrize("cliente", ["cliente_vendedor", "cliente_sin_rol"])
@pytest.mark.django_db
def test_roles_no_autorizados_no_consultan_ni_registran(cliente, request):
    api = request.getfixturevalue(cliente)
    assert api.get(RUTA).status_code == 403
    assert api.post(RUTA, {}, format="json").status_code == 403


@pytest.mark.django_db
def test_sin_autenticacion_recibe_401():
    respuesta = APIClient().get(RUTA)
    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["codigo"] == "no_autenticado"


@pytest.mark.django_db
def test_ajustes_son_inmutables_por_api(cliente_administrador, presentacion):
    ajuste = registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad="1",
        motivo="Conteo",
        usuario=cliente_administrador.handler._force_user,
    )

    for metodo in (
        lambda: cliente_administrador.put(f"{RUTA}{ajuste.pk}/", {}, format="json"),
        lambda: cliente_administrador.patch(f"{RUTA}{ajuste.pk}/", {}, format="json"),
        lambda: cliente_administrador.delete(f"{RUTA}{ajuste.pk}/"),
    ):
        respuesta = metodo()
        assert respuesta.status_code == 405
        assert respuesta.json()["error"]["codigo"] == "metodo_no_permitido"


@pytest.mark.django_db
def test_listado_de_ajustes_no_agrega_consultas_por_registro(
    cliente_administrador,
    usuario_administrador,
    presentacion,
):
    def crear_ajustes(cantidad):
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

    crear_ajustes(3)
    consultas_tres = contar_consultas()
    crear_ajustes(7)
    consultas_diez = contar_consultas()

    assert consultas_diez == consultas_tres
