import pytest
from rest_framework.test import APIClient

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
CLIENTES_LECTURA = ["cliente_administrador", "cliente_almacenista", "cliente_vendedor"]
CLIENTES_ESCRITURA = ["cliente_administrador", "cliente_almacenista"]


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_listado_exige_autenticacion(recurso):
    respuesta = APIClient().get(RUTAS[recurso])

    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["codigo"] == "no_autenticado"


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_usuario_sin_rol_no_puede_leer(recurso, cliente_sin_rol):
    respuesta = cliente_sin_rol.get(RUTAS[recurso])

    assert respuesta.status_code == 403
    assert respuesta.json()["error"]["codigo"] == "sin_permiso"


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.parametrize("fixture_cliente", CLIENTES_LECTURA)
@pytest.mark.django_db
def test_roles_operativos_pueden_leer(recurso, fixture_cliente, request):
    cliente = request.getfixturevalue(fixture_cliente)

    respuesta = cliente.get(RUTAS[recurso])

    assert respuesta.status_code == 200
    assert set(respuesta.json()) == {"count", "next", "previous", "results"}


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_vendedor_no_puede_crear(recurso, cliente_vendedor, payloads_catalogo):
    respuesta = cliente_vendedor.post(
        RUTAS[recurso],
        payloads_catalogo[recurso],
        format="json",
    )

    assert respuesta.status_code == 403
    assert respuesta.json()["error"]["codigo"] == "sin_permiso"


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.parametrize("fixture_cliente", CLIENTES_ESCRITURA)
@pytest.mark.django_db
def test_admin_y_almacenista_pueden_crear(
    recurso,
    fixture_cliente,
    request,
    payloads_catalogo,
):
    cliente = request.getfixturevalue(fixture_cliente)

    respuesta = cliente.post(RUTAS[recurso], payloads_catalogo[recurso], format="json")

    assert respuesta.status_code == 201, respuesta.json()


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_vendedor_no_puede_desactivar(recurso, cliente_vendedor, objetos_catalogo):
    objeto = objetos_catalogo[recurso]

    respuesta = cliente_vendedor.patch(
        f"{RUTAS[recurso]}{objeto.pk}/",
        {"activo": False},
        format="json",
    )

    assert respuesta.status_code == 403
    assert respuesta.json()["error"]["codigo"] == "sin_permiso"


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_delete_no_esta_permitido(recurso, cliente_administrador, objetos_catalogo):
    objeto = objetos_catalogo[recurso]

    respuesta = cliente_administrador.delete(f"{RUTAS[recurso]}{objeto.pk}/")

    assert respuesta.status_code == 405
    assert respuesta.json()["error"]["codigo"] == "metodo_no_permitido"

    objeto.refresh_from_db()
    assert objeto.pk is not None
