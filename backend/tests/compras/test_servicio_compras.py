from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.test.utils import CaptureQueriesContext

from compras.models import Compra, DetalleCompra, Proveedor
from compras.services import agregar_detalle, confirmar_compra, crear_compra
from inventario.models import MovimientoInventario


@pytest.mark.django_db
def test_crea_borrador_con_auditoria(usuario, proveedor):
    compra = crear_compra(
        proveedor=proveedor,
        numero_factura_proveedor="  FAC-100  ",
        fecha_documento=date(2026, 2, 1),
        usuario=usuario,
    )

    assert compra.numero_factura_proveedor == "FAC-100"
    assert compra.confirmada_en is None
    assert compra.creado_por == usuario
    assert compra.actualizado_por == usuario


@pytest.mark.parametrize("numero", ["", "   ", None])
@pytest.mark.django_db
def test_rechaza_factura_vacia(numero, usuario, proveedor):
    with pytest.raises(ValidationError):
        crear_compra(
            proveedor=proveedor,
            numero_factura_proveedor=numero,
            fecha_documento=date(2026, 2, 1),
            usuario=usuario,
        )


@pytest.mark.django_db
def test_rechaza_proveedor_sin_guardar(usuario):
    proveedor = Proveedor(nombre="Sin guardar", rif="J-00000000-1")

    with pytest.raises(ValidationError):
        crear_compra(
            proveedor=proveedor,
            numero_factura_proveedor="FAC-1",
            fecha_documento=date(2026, 2, 1),
            usuario=usuario,
        )


@pytest.mark.django_db
def test_rechaza_fecha_invalida(usuario, proveedor):
    with pytest.raises(ValidationError):
        crear_compra(
            proveedor=proveedor,
            numero_factura_proveedor="FAC-1",
            fecha_documento="2026-02-01",
            usuario=usuario,
        )


@pytest.mark.django_db
def test_rechaza_usuario_sin_guardar(proveedor):
    with pytest.raises(ValidationError):
        crear_compra(
            proveedor=proveedor,
            numero_factura_proveedor="FAC-1",
            fecha_documento=date(2026, 2, 1),
            usuario=None,
        )


@pytest.mark.django_db
def test_agrega_detalle_y_cuantiza(usuario, compra, presentacion):
    detalle = agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("2.3456"),
        costo_unitario=Decimal("1.23456"),
        usuario=usuario,
    )

    assert detalle.compra == compra
    assert detalle.cantidad == Decimal("2.346")
    assert detalle.costo_unitario == Decimal("1.2346")
    assert detalle.creado_por == usuario
    assert detalle.actualizado_por == usuario


@pytest.mark.django_db
def test_rechaza_detalle_duplicado(usuario, compra, presentacion, detalle):
    with pytest.raises(ValidationError):
        agregar_detalle(
            compra=compra,
            presentacion=presentacion,
            cantidad=Decimal("1.000"),
            costo_unitario=Decimal("1.0000"),
            usuario=usuario,
        )


@pytest.mark.parametrize("cantidad", [Decimal("0"), Decimal("-1"), "no-es-numero", None])
@pytest.mark.django_db
def test_rechaza_cantidad_invalida(cantidad, usuario, compra, presentacion):
    with pytest.raises(ValidationError):
        agregar_detalle(
            compra=compra,
            presentacion=presentacion,
            cantidad=cantidad,
            costo_unitario=Decimal("1.0000"),
            usuario=usuario,
        )

    assert DetalleCompra.objects.count() == 0


@pytest.mark.django_db
def test_rechaza_costo_negativo(usuario, compra, presentacion):
    with pytest.raises(ValidationError):
        agregar_detalle(
            compra=compra,
            presentacion=presentacion,
            cantidad=Decimal("1.000"),
            costo_unitario=Decimal("-0.0001"),
            usuario=usuario,
        )

    assert DetalleCompra.objects.count() == 0


@pytest.mark.django_db
def test_rechaza_agregar_a_compra_confirmada(
    usuario,
    compra,
    presentacion,
    segunda_presentacion,
):
    agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("1.000"),
        costo_unitario=Decimal("1.0000"),
        usuario=usuario,
    )
    confirmar_compra(compra=compra, usuario=usuario)

    with pytest.raises(ValidationError):
        agregar_detalle(
            compra=compra,
            presentacion=segunda_presentacion,
            cantidad=Decimal("1.000"),
            costo_unitario=Decimal("1.0000"),
            usuario=usuario,
        )


@pytest.mark.django_db
def test_confirma_compra_con_una_linea(usuario, compra, presentacion):
    detalle = agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("10.000"),
        costo_unitario=Decimal("8.0000"),
        usuario=usuario,
    )

    resultado = confirmar_compra(compra=compra, usuario=usuario)

    movimiento = MovimientoInventario.objects.get(detalle_compra=detalle)
    presentacion.refresh_from_db()

    assert resultado.esta_confirmada is True
    assert resultado.confirmada_en is not None
    assert movimiento.tipo == MovimientoInventario.Tipo.ENTRADA_COMPRA
    assert movimiento.presentacion_id == detalle.presentacion_id
    assert movimiento.cantidad == Decimal("10.000")
    assert movimiento.saldo_anterior == Decimal("0.000")
    assert movimiento.saldo_resultante == Decimal("10.000")
    assert movimiento.creado_por == usuario
    assert presentacion.existencia_actual == Decimal("10.000")
    assert presentacion.costo_promedio == Decimal("8.0000")


@pytest.mark.django_db
def test_confirma_varias_presentaciones_en_orden(
    usuario,
    compra,
    presentacion,
    segunda_presentacion,
):
    detalle_segunda = agregar_detalle(
        compra=compra,
        presentacion=segunda_presentacion,
        cantidad=Decimal("3.000"),
        costo_unitario=Decimal("5.0000"),
        usuario=usuario,
    )
    detalle_primera = agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("2.000"),
        costo_unitario=Decimal("4.0000"),
        usuario=usuario,
    )

    confirmar_compra(compra=compra, usuario=usuario)

    movimientos = list(MovimientoInventario.objects.order_by("id"))
    assert [movimiento.presentacion_id for movimiento in movimientos] == sorted(
        [detalle_segunda.presentacion_id, detalle_primera.presentacion_id]
    )
    assert MovimientoInventario.objects.count() == 2


@pytest.mark.django_db
def test_rechaza_confirmar_sin_detalles(usuario, compra):
    with pytest.raises(ValidationError):
        confirmar_compra(compra=compra, usuario=usuario)

    compra.refresh_from_db()

    assert compra.esta_confirmada is False
    assert MovimientoInventario.objects.count() == 0


@pytest.mark.django_db
def test_rechaza_doble_confirmacion(usuario, compra, presentacion):
    agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("1.000"),
        costo_unitario=Decimal("1.0000"),
        usuario=usuario,
    )
    confirmar_compra(compra=compra, usuario=usuario)

    with pytest.raises(ValidationError):
        confirmar_compra(compra=compra, usuario=usuario)

    assert MovimientoInventario.objects.count() == 1


@pytest.mark.django_db
def test_confirmacion_es_atomica(usuario, compra, presentacion, monkeypatch):
    agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("10.000"),
        costo_unitario=Decimal("8.0000"),
        usuario=usuario,
    )

    def fallar(*args, **kwargs):
        raise RuntimeError("fallo al crear el movimiento")

    monkeypatch.setattr(MovimientoInventario.objects, "create", fallar)

    with pytest.raises(RuntimeError):
        confirmar_compra(compra=compra, usuario=usuario)

    compra.refresh_from_db()
    presentacion.refresh_from_db()

    assert compra.esta_confirmada is False
    assert MovimientoInventario.objects.count() == 0
    assert presentacion.existencia_actual == Decimal("0")
    assert presentacion.costo_promedio == Decimal("0")


@pytest.mark.django_db
def test_bloquea_compra_y_presentaciones(usuario, compra, presentacion):
    agregar_detalle(
        compra=compra,
        presentacion=presentacion,
        cantidad=Decimal("1.000"),
        costo_unitario=Decimal("1.0000"),
        usuario=usuario,
    )

    with CaptureQueriesContext(connection) as consultas:
        confirmar_compra(compra=compra, usuario=usuario)

    sqls = [consulta["sql"] for consulta in consultas.captured_queries]

    assert any("compras_compra" in sql and "FOR UPDATE" in sql for sql in sqls)
    bloqueos_presentacion = [
        sql for sql in sqls if "catalogo_presentacion" in sql and "FOR UPDATE" in sql
    ]
    assert bloqueos_presentacion
    assert all("ORDER BY" in sql.upper() for sql in bloqueos_presentacion)


@pytest.mark.django_db
def test_rechaza_compra_sin_guardar(usuario, proveedor):
    compra = Compra(
        numero_factura_proveedor="FAC-X",
        fecha_documento=date(2026, 1, 1),
        proveedor=proveedor,
        creado_por=usuario,
        actualizado_por=usuario,
    )

    with pytest.raises(ValidationError):
        confirmar_compra(compra=compra, usuario=usuario)
