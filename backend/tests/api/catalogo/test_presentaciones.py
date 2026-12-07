from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from catalogo.models import (
    Categoria,
    FormatoPresentacion,
    Marca,
    Presentacion,
    Producto,
)
from inventario.models import MovimientoInventario
from inventario.services import registrar_ajuste

RUTA = "/api/presentaciones/"


def _payload(producto, formato, sku, **datos):
    valores = {
        "producto": producto.pk,
        "formato_presentacion": formato.pk,
        "sku": sku,
        "precio_venta": "10.00",
    }
    valores.update(datos)
    return valores


def _crear_escenario_busqueda(usuario, unidad, sufijo, codigo_barras=None):
    if codigo_barras is None:
        codigo_barras = f"7590000000{ord(sufijo[0])}"

    categoria = Categoria.objects.create(
        nombre=f"Categoría Búsqueda {sufijo}",
        creado_por=usuario,
        actualizado_por=usuario,
    )
    marca = Marca.objects.create(
        nombre=f"Marca Búsqueda {sufijo}",
        creado_por=usuario,
        actualizado_por=usuario,
    )
    producto = Producto.objects.create(
        nombre=f"Esmalte Búsqueda {sufijo}",
        categoria=categoria,
        marca=marca,
        creado_por=usuario,
        actualizado_por=usuario,
    )
    formato = FormatoPresentacion.objects.create(
        nombre=f"Formato Búsqueda {sufijo}",
        unidad_medida=unidad,
        contenido=Decimal("1.000"),
        creado_por=usuario,
        actualizado_por=usuario,
    )
    presentacion = Presentacion.objects.create(
        producto=producto,
        formato_presentacion=formato,
        sku=f"SKU-BUS-{sufijo}",
        codigo_barras=codigo_barras,
        precio_venta=Decimal("10.00"),
        creado_por=usuario,
        actualizado_por=usuario,
    )
    return categoria, marca, producto, formato, presentacion


@pytest.mark.django_db
def test_crea_presentacion_con_campos_calculados(
    cliente_administrador,
    producto,
    formato,
):
    respuesta = cliente_administrador.post(
        RUTA,
        _payload(
            producto,
            formato,
            "SKU-CREADA-001",
            codigo_barras="7591111111111",
            stock_minimo="0.000",
        ),
        format="json",
    )

    assert respuesta.status_code == 201, respuesta.json()
    datos = respuesta.json()
    assert datos["producto"] == producto.pk
    assert datos["producto_nombre"] == producto.nombre
    assert datos["categoria_nombre"] == producto.categoria.nombre
    assert datos["marca_nombre"] == producto.marca.nombre
    assert datos["formato_presentacion"] == formato.pk
    assert datos["formato_presentacion_nombre"] == formato.nombre
    assert datos["costo_promedio"] == "0.0000"
    assert datos["existencia_actual"] == "0.000"
    assert datos["bajo_stock"] is True
    assert datos["activo"] is True


@pytest.mark.django_db
def test_costo_promedio_es_solo_lectura(cliente_administrador, producto, formato):
    respuesta = cliente_administrador.post(
        RUTA,
        _payload(
            producto,
            formato,
            "SKU-COSTO-001",
            costo_promedio="99.9900",
        ),
        format="json",
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["costo_promedio"] == "0.0000"
    presentacion = Presentacion.objects.get(pk=respuesta.json()["id"])
    assert presentacion.costo_promedio == Decimal("0.0000")


@pytest.mark.django_db
def test_codigo_barras_vacio_se_guarda_como_null(
    cliente_administrador,
    producto,
    formato,
):
    respuesta = cliente_administrador.post(
        RUTA,
        _payload(producto, formato, "SKU-BARRAS-VACIA", codigo_barras=""),
        format="json",
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["codigo_barras"] is None
    assert Presentacion.objects.get(pk=respuesta.json()["id"]).codigo_barras is None


@pytest.mark.parametrize(
    "termino",
    [
        "Esmalte Búsqueda Pres",
        "SKU-BUS-Pres",
        "759000000099",
        "Categoría Búsqueda Pres",
        "Marca Búsqueda Pres",
    ],
)
@pytest.mark.django_db
def test_busqueda_por_nombre_sku_codigo_categoria_y_marca(
    termino,
    cliente_administrador,
    usuario,
    unidad,
):
    _, _, _, _, presentacion = _crear_escenario_busqueda(
        usuario,
        unidad,
        "Pres",
        "759000000099",
    )

    respuesta = cliente_administrador.get(RUTA, {"buscar": termino})

    assert respuesta.status_code == 200
    assert respuesta.json()["count"] == 1
    assert respuesta.json()["results"][0]["id"] == presentacion.pk


@pytest.mark.django_db
def test_filtros_por_categoria_marca_y_producto(
    cliente_administrador,
    usuario,
    unidad,
):
    categoria_a, marca_a, producto_a, _, presentacion_a = _crear_escenario_busqueda(
        usuario,
        unidad,
        "A",
    )
    _, _, _, _, presentacion_b = _crear_escenario_busqueda(usuario, unidad, "B")

    por_categoria = cliente_administrador.get(RUTA, {"categoria": categoria_a.pk})
    por_marca = cliente_administrador.get(RUTA, {"marca": marca_a.pk})
    por_producto = cliente_administrador.get(RUTA, {"producto": producto_a.pk})

    assert [item["id"] for item in por_categoria.json()["results"]] == [presentacion_a.pk]
    assert [item["id"] for item in por_marca.json()["results"]] == [presentacion_a.pk]
    assert [item["id"] for item in por_producto.json()["results"]] == [presentacion_a.pk]
    assert presentacion_b.pk not in [item["id"] for item in por_categoria.json()["results"]]


@pytest.mark.parametrize(
    ("parametro", "valor"),
    [("categoria", "abc"), ("marca", "xyz"), ("producto", "nope")],
)
@pytest.mark.django_db
def test_filtros_invalidos_devuelven_validacion(
    parametro,
    valor,
    cliente_administrador,
):
    respuesta = cliente_administrador.get(RUTA, {parametro: valor})

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert parametro in respuesta.json()["error"]["detalles"]


@pytest.mark.django_db
def test_existencia_actual_y_bajo_stock(
    cliente_administrador,
    usuario,
    crear_presentacion,
    producto,
    formato,
):
    presentacion = crear_presentacion(
        producto,
        formato,
        sku="SKU-STOCK-001",
        stock_minimo=Decimal("5.000"),
    )
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad="5",
        motivo="Conteo",
        usuario=usuario,
    )

    respuesta = cliente_administrador.get(f"{RUTA}{presentacion.pk}/")

    assert respuesta.status_code == 200
    assert respuesta.json()["existencia_actual"] == "5.000"
    assert respuesta.json()["bajo_stock"] is True


@pytest.mark.django_db
def test_presentacion_inactiva_no_se_marca_bajo_stock(
    cliente_administrador,
    usuario,
    crear_presentacion,
    producto,
    formato,
):
    presentacion = crear_presentacion(
        producto,
        formato,
        sku="SKU-STOCK-INACTIVA",
        stock_minimo=Decimal("5.000"),
    )
    registrar_ajuste(
        presentacion=presentacion,
        tipo="ajuste_positivo",
        cantidad="5",
        motivo="Conteo",
        usuario=usuario,
    )
    cliente_administrador.patch(
        f"{RUTA}{presentacion.pk}/",
        {"activo": False},
        format="json",
    )

    respuesta = cliente_administrador.get(f"{RUTA}{presentacion.pk}/")

    assert respuesta.status_code == 200
    assert respuesta.json()["existencia_actual"] == "5.000"
    assert respuesta.json()["bajo_stock"] is False


@pytest.mark.django_db
def test_filtro_bajo_stock_solo_incluye_presentaciones_activas_en_el_minimo(
    cliente_administrador,
    usuario,
    crear_presentacion,
    producto,
    formato,
    otro_formato,
):
    en_minimo = crear_presentacion(
        producto,
        formato,
        sku="SKU-FILTRO-MINIMO",
        stock_minimo=Decimal("3.000"),
    )
    sobre_minimo = crear_presentacion(
        producto,
        otro_formato,
        sku="SKU-FILTRO-SOBRE",
        stock_minimo=Decimal("3.000"),
    )
    registrar_ajuste(
        presentacion=sobre_minimo,
        tipo="ajuste_positivo",
        cantidad="3",
        motivo="Stock sobre mínimo",
        usuario=usuario,
    )
    en_minimo.activo = False
    en_minimo.save(update_fields=["activo"])

    respuesta = cliente_administrador.get(RUTA, {"bajo_stock": "true", "activo": "true"})

    assert respuesta.status_code == 200
    assert [item["id"] for item in respuesta.json()["results"]] == [sobre_minimo.pk]


@pytest.mark.django_db
def test_filtro_bajo_stock_invalido_devuelve_validacion(cliente_administrador):
    respuesta = cliente_administrador.get(RUTA, {"bajo_stock": "quizas"})

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert "bajo_stock" in respuesta.json()["error"]["detalles"]


@pytest.mark.django_db
def test_ultimo_saldo_por_id_cuando_hay_empate_de_fecha(
    cliente_administrador,
    usuario,
    crear_presentacion,
    producto,
    formato,
):
    presentacion = crear_presentacion(producto, formato, sku="SKU-EMPATE-001")
    fecha = timezone.make_aware(datetime(2026, 1, 1, 12, 0, 0))

    with patch("django.utils.timezone.now", return_value=fecha):
        registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_positivo",
            cantidad="5",
            motivo="Primero",
            usuario=usuario,
        )
        registrar_ajuste(
            presentacion=presentacion,
            tipo="ajuste_positivo",
            cantidad="6",
            motivo="Segundo",
            usuario=usuario,
        )

    movimientos = list(
        MovimientoInventario.objects.filter(presentacion=presentacion).order_by("id")
    )

    assert [movimiento.creado_en for movimiento in movimientos] == [fecha, fecha]
    assert [movimiento.saldo_resultante for movimiento in movimientos] == [
        Decimal("5.000"),
        Decimal("11.000"),
    ]

    respuesta = cliente_administrador.get(f"{RUTA}{presentacion.pk}/")
    assert respuesta.json()["existencia_actual"] == "11.000"


@pytest.mark.django_db
def test_listado_no_tiene_n_plus_one(cliente_administrador, usuario, producto, unidad):
    def crear_presentaciones(desde, hasta):
        for indice in range(desde, hasta):
            formato = FormatoPresentacion.objects.create(
                nombre=f"Formato N+1 {indice}",
                unidad_medida=unidad,
                contenido=Decimal("1.000"),
                creado_por=usuario,
                actualizado_por=usuario,
            )
            Presentacion.objects.create(
                producto=producto,
                formato_presentacion=formato,
                sku=f"SKU-N1-{indice:03d}",
                precio_venta=Decimal("10.00"),
                creado_por=usuario,
                actualizado_por=usuario,
            )

    def contar_consultas():
        with CaptureQueriesContext(connection) as contexto:
            respuesta = cliente_administrador.get(RUTA)
            assert respuesta.status_code == 200
        return len(contexto), respuesta.json()

    crear_presentaciones(0, 3)
    consultas_tres, datos_tres = contar_consultas()

    crear_presentaciones(3, 10)
    consultas_diez, datos_diez = contar_consultas()

    assert len(datos_tres["results"]) == 3
    assert len(datos_diez["results"]) == 10
    assert consultas_tres == consultas_diez


@pytest.mark.django_db
def test_sku_duplicado_activo_e_inactivo(
    cliente_administrador,
    producto,
    formato,
    otro_formato,
):
    cliente_administrador.post(
        RUTA,
        _payload(producto, formato, "SKU-DUP-001"),
        format="json",
    )

    activo = cliente_administrador.post(
        RUTA,
        _payload(producto, otro_formato, "SKU-DUP-001"),
        format="json",
    )

    assert activo.status_code == 400
    assert activo.json()["error"]["codigo"] == "validacion"
    mensajes_activo = str(activo.json()["error"]["detalles"])
    assert "activo" in mensajes_activo

    presentacion = Presentacion.objects.get(sku="SKU-DUP-001")
    cliente_administrador.patch(
        f"{RUTA}{presentacion.pk}/",
        {"activo": False},
        format="json",
    )

    inactivo = cliente_administrador.post(
        RUTA,
        _payload(producto, otro_formato, "SKU-DUP-001"),
        format="json",
    )

    assert inactivo.status_code == 400
    mensajes_inactivo = str(inactivo.json()["error"]["detalles"])
    assert "inactivo" in mensajes_inactivo
    assert "reactivar" in mensajes_inactivo


@pytest.mark.django_db
def test_codigo_barras_duplicado_inactivo(
    cliente_administrador,
    producto,
    formato,
    otro_formato,
):
    primera = cliente_administrador.post(
        RUTA,
        _payload(
            producto,
            formato,
            "SKU-BARRAS-001",
            codigo_barras="7592222222222",
        ),
        format="json",
    ).json()
    cliente_administrador.patch(
        f"{RUTA}{primera['id']}/",
        {"activo": False},
        format="json",
    )

    respuesta = cliente_administrador.post(
        RUTA,
        _payload(
            producto,
            otro_formato,
            "SKU-BARRAS-002",
            codigo_barras="7592222222222",
        ),
        format="json",
    )

    assert respuesta.status_code == 400
    mensajes = str(respuesta.json()["error"]["detalles"])
    assert "inactivo" in mensajes
    assert "reactivar" in mensajes


@pytest.mark.django_db
def test_producto_y_formato_duplicados_sugieren_reactivar(
    cliente_administrador,
    producto,
    formato,
):
    primera = cliente_administrador.post(
        RUTA,
        _payload(producto, formato, "SKU-FORMATO-001"),
        format="json",
    ).json()
    cliente_administrador.patch(
        f"{RUTA}{primera['id']}/",
        {"activo": False},
        format="json",
    )

    respuesta = cliente_administrador.post(
        RUTA,
        _payload(producto, formato, "SKU-FORMATO-002"),
        format="json",
    )

    assert respuesta.status_code == 400
    mensajes = str(respuesta.json()["error"]["detalles"])
    assert "formato_presentacion" in mensajes
    assert "inactivo" in mensajes
    assert "reactivar" in mensajes


@pytest.mark.django_db
def test_rechaza_producto_inactivo(cliente_administrador, producto, formato):
    producto.activo = False
    producto.save(update_fields=["activo"])

    respuesta = cliente_administrador.post(
        RUTA,
        _payload(producto, formato, "SKU-PRODUCTO-INACTIVO"),
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert "producto" in respuesta.json()["error"]["detalles"]


@pytest.mark.django_db
def test_rechaza_cambio_a_producto_inactivo(
    cliente_administrador,
    usuario,
    producto,
    formato,
    otro_formato,
):
    presentacion = cliente_administrador.post(
        RUTA,
        _payload(producto, formato, "SKU-PRODUCTO-ACTIVO"),
        format="json",
    ).json()

    inactivo = Producto.objects.create(
        nombre="Producto Inactivo",
        categoria=producto.categoria,
        marca=producto.marca,
        activo=False,
        creado_por=usuario,
        actualizado_por=usuario,
    )

    respuesta = cliente_administrador.patch(
        f"{RUTA}{presentacion['id']}/",
        {"producto": inactivo.pk, "formato_presentacion": otro_formato.pk},
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert "producto" in respuesta.json()["error"]["detalles"]


@pytest.mark.django_db
def test_rechaza_formato_inactivo(cliente_administrador, producto, otro_formato):
    otro_formato.activo = False
    otro_formato.save(update_fields=["activo"])

    respuesta = cliente_administrador.post(
        RUTA,
        _payload(producto, otro_formato, "SKU-FORMATO-INACTIVO"),
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert "formato_presentacion" in respuesta.json()["error"]["detalles"]


@pytest.mark.parametrize(
    ("campo", "valor"),
    [("precio_venta", "-1"), ("stock_minimo", "-1")],
)
@pytest.mark.django_db
def test_valores_negativos_devuelven_validacion(
    campo,
    valor,
    cliente_administrador,
    producto,
    formato,
):
    payload = _payload(producto, formato, f"SKU-NEG-{campo}")
    payload[campo] = valor

    respuesta = cliente_administrador.post(RUTA, payload, format="json")

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert campo in respuesta.json()["error"]["detalles"]
