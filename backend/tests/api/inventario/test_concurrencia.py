from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from django.db import close_old_connections
from rest_framework.test import APIClient

from inventario.models import AjusteInventario, MovimientoInventario
from inventario.services import registrar_ajuste

RUTA = "/api/inventario/ajustes/"


def _registrar_en_hilo(usuario_id, presentacion_id, payload):
    close_old_connections()
    try:
        from django.contrib.auth import get_user_model

        from catalogo.models import Presentacion

        usuario = get_user_model().objects.get(pk=usuario_id)
        presentacion = Presentacion.objects.get(pk=presentacion_id)
        cliente = APIClient()
        cliente.force_authenticate(usuario)
        respuesta = cliente.post(
            RUTA,
            {
                "presentacion": presentacion.pk,
                **payload,
            },
            format="json",
        )
        return respuesta.status_code, respuesta.json()
    finally:
        close_old_connections()


@pytest.mark.django_db(transaction=True)
def test_dos_ajustes_positivos_concurrentes_conservan_la_cadena(
    usuario_administrador,
    presentacion,
):
    payload = {"tipo": "ajuste_positivo", "cantidad": "3", "motivo": "Conteo simultáneo"}
    with ThreadPoolExecutor(max_workers=2) as executor:
        resultados = list(
            executor.map(
                lambda _: _registrar_en_hilo(
                    usuario_administrador.pk,
                    presentacion.pk,
                    payload,
                ),
                range(2),
            )
        )

    assert [estado for estado, _ in resultados] == [201, 201]
    movimientos = list(
        MovimientoInventario.objects.filter(presentacion=presentacion).order_by("id")
    )
    assert [mov.saldo_anterior for mov in movimientos] == [
        Decimal("0.000"),
        Decimal("3.000"),
    ]
    assert [mov.saldo_resultante for mov in movimientos] == [
        Decimal("3.000"),
        Decimal("6.000"),
    ]


@pytest.mark.django_db(transaction=True)
def test_solo_un_ajuste_negativo_concurrente_puede_consumir_el_stock(
    usuario_administrador,
    presentacion,
):
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad="5",
        motivo="Stock inicial",
        usuario=usuario_administrador,
    )
    payload = {"tipo": "ajuste_negativo", "cantidad": "4", "motivo": "Corrección simultánea"}

    with ThreadPoolExecutor(max_workers=2) as executor:
        resultados = list(
            executor.map(
                lambda _: _registrar_en_hilo(
                    usuario_administrador.pk,
                    presentacion.pk,
                    payload,
                ),
                range(2),
            )
        )

    assert sorted(estado for estado, _ in resultados) == [201, 400]
    movimientos = list(
        MovimientoInventario.objects.filter(presentacion=presentacion).order_by("id")
    )
    assert len(movimientos) == 2
    assert movimientos[-1].saldo_resultante == Decimal("1.000")
    assert AjusteInventario.objects.filter(presentacion=presentacion).count() == 2
