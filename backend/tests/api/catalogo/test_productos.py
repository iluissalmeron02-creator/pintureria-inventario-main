import pytest

from catalogo.models import Categoria, Marca, Producto

RUTA = "/api/productos/"


def _crear_categoria(usuario, nombre):
    return Categoria.objects.create(
        nombre=nombre,
        creado_por=usuario,
        actualizado_por=usuario,
    )


def _crear_marca(usuario, nombre):
    return Marca.objects.create(
        nombre=nombre,
        creado_por=usuario,
        actualizado_por=usuario,
    )


@pytest.mark.django_db
def test_crea_producto_con_relaciones(
    cliente_administrador,
    usuario_administrador,
    categoria,
    marca,
):
    respuesta = cliente_administrador.post(
        RUTA,
        {"nombre": "Producto Nuevo", "categoria": categoria.pk, "marca": marca.pk},
        format="json",
    )

    assert respuesta.status_code == 201, respuesta.json()
    datos = respuesta.json()
    assert datos["nombre"] == "Producto Nuevo"
    assert datos["categoria"] == categoria.pk
    assert datos["categoria_nombre"] == categoria.nombre
    assert datos["marca"] == marca.pk
    assert datos["marca_nombre"] == marca.nombre
    assert datos["color"] is None
    assert datos["acabado"] is None
    assert datos["activo"] is True

    producto = Producto.objects.get(pk=datos["id"])
    assert producto.creado_por_id == usuario_administrador.pk
    assert producto.actualizado_por_id == usuario_administrador.pk


@pytest.mark.django_db
def test_crea_producto_con_color_y_acabado(
    cliente_administrador,
    categoria,
    marca,
    color,
    acabado,
):
    respuesta = cliente_administrador.post(
        RUTA,
        {
            "nombre": "Producto Con Acabado",
            "categoria": categoria.pk,
            "marca": marca.pk,
            "color": color.pk,
            "acabado": acabado.pk,
        },
        format="json",
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["color_nombre"] == color.nombre
    assert respuesta.json()["acabado_nombre"] == acabado.nombre


@pytest.mark.django_db
def test_busqueda_por_nombre_categoria_y_marca(cliente_administrador, usuario):
    categoria_a = _crear_categoria(usuario, "Categoría Búsqueda")
    categoria_b = _crear_categoria(usuario, "Categoría Otros")
    marca_a = _crear_marca(usuario, "Marca Búsqueda")
    marca_b = _crear_marca(usuario, "Marca Otros")

    buscado = Producto.objects.create(
        nombre="Producto Búsqueda",
        categoria=categoria_a,
        marca=marca_a,
        creado_por=usuario,
        actualizado_por=usuario,
    )
    Producto.objects.create(
        nombre="Producto Otros",
        categoria=categoria_b,
        marca=marca_b,
        creado_por=usuario,
        actualizado_por=usuario,
    )

    for termino in ("Producto Búsqueda", "Categoría Búsqueda", "Marca Búsqueda"):
        respuesta = cliente_administrador.get(RUTA, {"buscar": termino})

        assert respuesta.status_code == 200
        assert respuesta.json()["count"] == 1
        assert respuesta.json()["results"][0]["id"] == buscado.pk


@pytest.mark.django_db
def test_filtros_por_categoria_y_marca(cliente_administrador, usuario):
    categoria_a = _crear_categoria(usuario, "Categoría Filtro A")
    categoria_b = _crear_categoria(usuario, "Categoría Filtro B")
    marca_a = _crear_marca(usuario, "Marca Filtro A")
    marca_b = _crear_marca(usuario, "Marca Filtro B")

    producto_a = Producto.objects.create(
        nombre="Producto Filtro A",
        categoria=categoria_a,
        marca=marca_a,
        creado_por=usuario,
        actualizado_por=usuario,
    )
    producto_b = Producto.objects.create(
        nombre="Producto Filtro B",
        categoria=categoria_b,
        marca=marca_b,
        creado_por=usuario,
        actualizado_por=usuario,
    )

    por_categoria = cliente_administrador.get(RUTA, {"categoria": categoria_a.pk})
    por_marca = cliente_administrador.get(RUTA, {"marca": marca_b.pk})

    assert [item["id"] for item in por_categoria.json()["results"]] == [producto_a.pk]
    assert [item["id"] for item in por_marca.json()["results"]] == [producto_b.pk]


@pytest.mark.parametrize(("parametro", "valor"), [("categoria", "abc"), ("marca", "xyz")])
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
def test_rechaza_categoria_inactiva(cliente_administrador, categoria, marca):
    categoria.activo = False
    categoria.save(update_fields=["activo"])

    respuesta = cliente_administrador.post(
        RUTA,
        {"nombre": "Producto Categoría Inactiva", "categoria": categoria.pk, "marca": marca.pk},
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert "categoria" in respuesta.json()["error"]["detalles"]


@pytest.mark.django_db
def test_rechaza_marca_inactiva(cliente_administrador, categoria, marca):
    marca.activo = False
    marca.save(update_fields=["activo"])

    respuesta = cliente_administrador.post(
        RUTA,
        {"nombre": "Producto Marca Inactiva", "categoria": categoria.pk, "marca": marca.pk},
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert "marca" in respuesta.json()["error"]["detalles"]


@pytest.mark.django_db
def test_rechaza_cambio_a_categoria_inactiva(
    cliente_administrador,
    usuario,
    categoria,
    marca,
    producto,
):
    inactiva = _crear_categoria(usuario, "Categoría Inactiva")
    inactiva.activo = False
    inactiva.save(update_fields=["activo"])

    respuesta = cliente_administrador.patch(
        f"{RUTA}{producto.pk}/",
        {"categoria": inactiva.pk},
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert "categoria" in respuesta.json()["error"]["detalles"]


@pytest.mark.django_db
def test_categoria_inexistente_devuelve_validacion(cliente_administrador, marca):
    respuesta = cliente_administrador.post(
        RUTA,
        {"nombre": "Producto Inválido", "categoria": 999999, "marca": marca.pk},
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert "categoria" in respuesta.json()["error"]["detalles"]


@pytest.mark.django_db
def test_desactiva_y_reactiva_producto(cliente_administrador, producto):
    desactivado = cliente_administrador.patch(
        f"{RUTA}{producto.pk}/",
        {"activo": False},
        format="json",
    )
    reactivado = cliente_administrador.patch(
        f"{RUTA}{producto.pk}/",
        {"activo": True},
        format="json",
    )

    assert desactivado.status_code == 200
    assert desactivado.json()["activo"] is False
    assert reactivado.status_code == 200
    assert reactivado.json()["activo"] is True


@pytest.mark.django_db
def test_auditoria_de_actualizacion(
    cliente_administrador,
    cliente_almacenista,
    usuario_administrador,
    usuario_almacenista,
    categoria,
    marca,
):
    creado = cliente_administrador.post(
        RUTA,
        {"nombre": "Producto Auditoría", "categoria": categoria.pk, "marca": marca.pk},
        format="json",
    ).json()

    respuesta = cliente_almacenista.patch(
        f"{RUTA}{creado['id']}/",
        {"nombre": "Producto Auditoría Editado"},
        format="json",
    )

    assert respuesta.status_code == 200
    producto = Producto.objects.get(pk=creado["id"])
    assert producto.creado_por_id == usuario_administrador.pk
    assert producto.actualizado_por_id == usuario_almacenista.pk


@pytest.mark.django_db
def test_orden_estable_por_nombre_e_id(cliente_administrador, usuario, categoria, marca):
    primero = Producto.objects.create(
        nombre="Producto Orden",
        categoria=categoria,
        marca=marca,
        creado_por=usuario,
        actualizado_por=usuario,
    )
    segundo = Producto.objects.create(
        nombre="Producto Orden",
        categoria=categoria,
        marca=marca,
        creado_por=usuario,
        actualizado_por=usuario,
    )

    respuesta = cliente_administrador.get(RUTA, {"buscar": "Producto Orden"})

    ids = [item["id"] for item in respuesta.json()["results"]]
    assert ids == [primero.pk, segundo.pk]
