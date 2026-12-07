from datetime import date
from decimal import Decimal

import pytest

from compras.services import agregar_detalle, confirmar_compra, crear_compra
from inventario.services import registrar_ajuste


def cargar_existencia(presentacion, usuario, cantidad, costo):
    presentacion.costo_promedio = costo
    presentacion.save(update_fields=["costo_promedio"])
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad=cantidad,
        motivo="Carga inicial",
        usuario=usuario,
    )
    presentacion.refresh_from_db()


def comprar(usuario, proveedor, presentacion, *, cantidad, costo, factura):
    compra = crear_compra(
        proveedor=proveedor,
        numero_factura_proveedor=factura,
        fecha_documento=date(2026, 1, 15),
        usuario=usuario,
    )
    agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=cantidad,
        costo_unitario=costo,
        usuario=usuario,
    )
    confirmar_compra(compra=compra, usuario=usuario)
    presentacion.refresh_from_db()
    return compra


@pytest.mark.django_db
def test_costo_promedio_ponderado_rf_11(usuario, proveedor, presentacion):
    cargar_existencia(presentacion, usuario, Decimal("10.000"), Decimal("6.0000"))

    comprar(
        usuario,
        proveedor,
        presentacion,
        cantidad=Decimal("10.000"),
        costo=Decimal("8.0000"),
        factura="FAC-001",
    )

    assert presentacion.existencia_actual == Decimal("20.000")
    assert presentacion.costo_promedio == Decimal("7.0000")


@pytest.mark.django_db
def test_sin_existencia_el_costo_es_el_de_la_compra(usuario, proveedor, presentacion):
    comprar(
        usuario,
        proveedor,
        presentacion,
        cantidad=Decimal("5.000"),
        costo=Decimal("3.5000"),
        factura="FAC-001",
    )

    assert presentacion.existencia_actual == Decimal("5.000")
    assert presentacion.costo_promedio == Decimal("3.5000")


@pytest.mark.django_db
def test_costo_promedio_redondea_a_cuatro_decimales(usuario, proveedor, presentacion):
    cargar_existencia(presentacion, usuario, Decimal("1.000"), Decimal("1.0000"))

    comprar(
        usuario,
        proveedor,
        presentacion,
        cantidad=Decimal("2.000"),
        costo=Decimal("1.0001"),
        factura="FAC-001",
    )

    assert presentacion.costo_promedio == Decimal("1.0001")


@pytest.mark.django_db
def test_borrador_no_modifica_existencia_ni_costo(usuario, proveedor, presentacion):
    compra = crear_compra(
        proveedor=proveedor,
        numero_factura_proveedor="FAC-001",
        fecha_documento=date(2026, 1, 15),
        usuario=usuario,
    )
    agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("10.000"),
        costo_unitario=Decimal("8.0000"),
        usuario=usuario,
    )

    presentacion.refresh_from_db()

    assert presentacion.existencia_actual == Decimal("0")
    assert presentacion.costo_promedio == Decimal("0")


@pytest.mark.django_db
def test_ajuste_posterior_no_modifica_el_costo(usuario, proveedor, presentacion):
    comprar(
        usuario,
        proveedor,
        presentacion,
        cantidad=Decimal("10.000"),
        costo=Decimal("8.0000"),
        factura="FAC-001",
    )

    registrar_ajuste(
        presentacion=presentacion,
        tipo="merma",
        cantidad=Decimal("2.000"),
        motivo="Envase dañado",
        usuario=usuario,
    )
    presentacion.refresh_from_db()

    assert presentacion.existencia_actual == Decimal("8.000")
    assert presentacion.costo_promedio == Decimal("8.0000")


@pytest.mark.django_db
def test_la_segunda_compra_usa_el_costo_actualizado(usuario, proveedor, presentacion):
    comprar(
        usuario,
        proveedor,
        presentacion,
        cantidad=Decimal("10.000"),
        costo=Decimal("6.0000"),
        factura="FAC-001",
    )
    assert presentacion.costo_promedio == Decimal("6.0000")

    comprar(
        usuario,
        proveedor,
        presentacion,
        cantidad=Decimal("10.000"),
        costo=Decimal("8.0000"),
        factura="FAC-002",
    )

    assert presentacion.existencia_actual == Decimal("20.000")
    assert presentacion.costo_promedio == Decimal("7.0000")
