import pytest

from usuarios.roles import puede_ver_costos

RUTAS = {
    "categorias": "/api/categorias/",
    "marcas": "/api/marcas/",
    "unidades-medida": "/api/unidades-medida/",
    "colores": "/api/colores/",
    "acabados": "/api/acabados/",
    "formatos-presentacion": "/api/formatos-presentacion/",
    "productos": "/api/productos/",
    "presentaciones": "/api/presentaciones/",
}

RECURSOS = list(RUTAS)


def _contiene_clave(datos, clave):
    if isinstance(datos, dict):
        return clave in datos or any(_contiene_clave(valor, clave) for valor in datos.values())
    if isinstance(datos, list):
        return any(_contiene_clave(valor, clave) for valor in datos)
    return False


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_vendedor_no_recibe_costo_en_listado(recurso, cliente_vendedor):
    respuesta = cliente_vendedor.get(RUTAS[recurso])

    assert respuesta.status_code == 200
    assert not _contiene_clave(respuesta.json(), "costo_promedio")


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_vendedor_no_recibe_costo_en_detalle(
    recurso,
    cliente_vendedor,
    objetos_catalogo,
):
    objeto = objetos_catalogo[recurso]

    respuesta = cliente_vendedor.get(f"{RUTAS[recurso]}{objeto.pk}/")

    assert respuesta.status_code == 200
    assert not _contiene_clave(respuesta.json(), "costo_promedio")


@pytest.mark.parametrize("fixture_cliente", ["cliente_administrador", "cliente_almacenista"])
@pytest.mark.django_db
def test_roles_permitidos_reciben_costo(
    fixture_cliente,
    request,
    objetos_catalogo,
):
    cliente = request.getfixturevalue(fixture_cliente)
    presentacion = objetos_catalogo["presentaciones"]

    listado = cliente.get(RUTAS["presentaciones"])
    detalle = cliente.get(f"{RUTAS['presentaciones']}{presentacion.pk}/")

    assert listado.status_code == 200
    assert detalle.status_code == 200
    assert "costo_promedio" in listado.json()["results"][0]
    assert "costo_promedio" in detalle.json()


@pytest.mark.django_db
def test_puede_ver_costos_solo_roles_permitidos(
    usuario_administrador,
    usuario_almacenista,
    usuario_vendedor,
    usuario_sin_rol,
):
    assert puede_ver_costos(usuario_administrador) is True
    assert puede_ver_costos(usuario_almacenista) is True
    assert puede_ver_costos(usuario_vendedor) is False
    assert puede_ver_costos(usuario_sin_rol) is False
