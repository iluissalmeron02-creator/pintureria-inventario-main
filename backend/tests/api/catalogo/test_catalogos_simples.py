import pytest

from catalogo.models import Acabado, Categoria, Color, FormatoPresentacion, Marca, UnidadMedida

RUTAS = {
    "categorias": "/api/categorias/",
    "marcas": "/api/marcas/",
    "unidades-medida": "/api/unidades-medida/",
    "colores": "/api/colores/",
    "acabados": "/api/acabados/",
    "formatos-presentacion": "/api/formatos-presentacion/",
}

RECURSOS = list(RUTAS)


def _mensajes(detalles):
    if isinstance(detalles, dict):
        for valor in detalles.values():
            yield from _mensajes(valor)
    elif isinstance(detalles, list):
        for valor in detalles:
            yield from _mensajes(valor)
    else:
        yield str(detalles)


@pytest.fixture
def recursos_simples(unidad):
    return {
        "categorias": {
            "modelo": Categoria,
            "payload": {"nombre": "Categoría API"},
        },
        "marcas": {
            "modelo": Marca,
            "payload": {"nombre": "Marca API"},
        },
        "unidades-medida": {
            "modelo": UnidadMedida,
            "payload": {"nombre": "Mililitro API", "abreviatura": "mlapi"},
        },
        "colores": {
            "modelo": Color,
            "payload": {"nombre": "Rojo API"},
        },
        "acabados": {
            "modelo": Acabado,
            "payload": {"nombre": "Brillante API"},
        },
        "formatos-presentacion": {
            "modelo": FormatoPresentacion,
            "payload": {
                "nombre": "Cuñete API",
                "unidad_medida": unidad.pk,
                "contenido": "18.900",
            },
        },
    }


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_crea_registro_con_auditoria(
    recurso,
    cliente_administrador,
    usuario_administrador,
    recursos_simples,
):
    configuracion = recursos_simples[recurso]

    respuesta = cliente_administrador.post(
        RUTAS[recurso],
        configuracion["payload"],
        format="json",
    )

    assert respuesta.status_code == 201, respuesta.json()
    datos = respuesta.json()
    assert datos["nombre"] == configuracion["payload"]["nombre"]
    assert datos["activo"] is True
    assert datos["creado_en"]
    assert datos["actualizado_en"]

    registro = configuracion["modelo"].objects.get(pk=datos["id"])
    assert registro.creado_por_id == usuario_administrador.pk
    assert registro.actualizado_por_id == usuario_administrador.pk


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_busqueda_por_nombre(recurso, cliente_administrador, recursos_simples):
    configuracion = recursos_simples[recurso]
    cliente_administrador.post(RUTAS[recurso], configuracion["payload"], format="json")

    respuesta = cliente_administrador.get(
        RUTAS[recurso],
        {"buscar": configuracion["payload"]["nombre"]},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["count"] == 1
    assert respuesta.json()["results"][0]["nombre"] == configuracion["payload"]["nombre"]


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_filtro_activo_y_reactivacion(recurso, cliente_administrador, recursos_simples):
    configuracion = recursos_simples[recurso]
    creado = cliente_administrador.post(
        RUTAS[recurso],
        configuracion["payload"],
        format="json",
    ).json()

    desactivado = cliente_administrador.patch(
        f"{RUTAS[recurso]}{creado['id']}/",
        {"activo": False},
        format="json",
    )
    assert desactivado.status_code == 200
    assert desactivado.json()["activo"] is False

    filtros = {"buscar": configuracion["payload"]["nombre"]}
    inactivos = cliente_administrador.get(
        RUTAS[recurso],
        {**filtros, "activo": "false"},
    )
    activos = cliente_administrador.get(
        RUTAS[recurso],
        {**filtros, "activo": "true"},
    )
    assert inactivos.json()["count"] == 1
    assert activos.json()["count"] == 0

    reactivado = cliente_administrador.patch(
        f"{RUTAS[recurso]}{creado['id']}/",
        {"activo": True},
        format="json",
    )
    assert reactivado.status_code == 200
    assert reactivado.json()["activo"] is True


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_duplicado_activo_informa_estado(recurso, cliente_administrador, recursos_simples):
    configuracion = recursos_simples[recurso]
    cliente_administrador.post(RUTAS[recurso], configuracion["payload"], format="json")

    respuesta = cliente_administrador.post(
        RUTAS[recurso],
        configuracion["payload"],
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    mensajes = " ".join(_mensajes(respuesta.json()["error"]["detalles"]))
    assert "activo" in mensajes
    assert "Ya existe" in mensajes


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_duplicado_inactivo_sugiere_reactivar(
    recurso,
    cliente_administrador,
    recursos_simples,
):
    configuracion = recursos_simples[recurso]
    creado = cliente_administrador.post(
        RUTAS[recurso],
        configuracion["payload"],
        format="json",
    ).json()
    cliente_administrador.patch(
        f"{RUTAS[recurso]}{creado['id']}/",
        {"activo": False},
        format="json",
    )

    respuesta = cliente_administrador.post(
        RUTAS[recurso],
        configuracion["payload"],
        format="json",
    )

    assert respuesta.status_code == 400
    mensajes = " ".join(_mensajes(respuesta.json()["error"]["detalles"]))
    assert "inactivo" in mensajes
    assert "reactivar" in mensajes


@pytest.mark.parametrize("recurso", RECURSOS)
@pytest.mark.django_db
def test_filtro_activo_invalido(recurso, cliente_administrador):
    respuesta = cliente_administrador.get(RUTAS[recurso], {"activo": "quizas"})

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert "activo" in respuesta.json()["error"]["detalles"]


@pytest.mark.django_db
def test_paginacion_de_50_y_orden_estable(cliente_administrador, usuario):
    Categoria.objects.bulk_create(
        [
            Categoria(
                nombre=f"Categoría {indice:03d}",
                creado_por=usuario,
                actualizado_por=usuario,
            )
            for indice in range(51)
        ]
    )

    primera_pagina = cliente_administrador.get(RUTAS["categorias"])
    segunda_pagina = cliente_administrador.get(RUTAS["categorias"], {"page": 2})

    assert primera_pagina.json()["count"] == 51
    assert len(primera_pagina.json()["results"]) == 50
    assert primera_pagina.json()["results"][0]["nombre"] == "Categoría 000"
    assert primera_pagina.json()["results"][-1]["nombre"] == "Categoría 049"
    assert len(segunda_pagina.json()["results"]) == 1
    assert segunda_pagina.json()["results"][0]["nombre"] == "Categoría 050"


@pytest.mark.django_db
def test_unidad_se_busca_por_abreviatura(cliente_administrador):
    cliente_administrador.post(
        RUTAS["unidades-medida"],
        {"nombre": "Mililitro Búsqueda", "abreviatura": "mlbus"},
        format="json",
    )

    respuesta = cliente_administrador.get(RUTAS["unidades-medida"], {"buscar": "mlbus"})

    assert respuesta.json()["count"] == 1
    assert respuesta.json()["results"][0]["abreviatura"] == "mlbus"


@pytest.mark.django_db
def test_formato_se_busca_por_nombre_de_unidad(cliente_administrador, unidad):
    cliente_administrador.post(
        RUTAS["formatos-presentacion"],
        {"nombre": "Botella Búsqueda", "unidad_medida": unidad.pk, "contenido": "0.500"},
        format="json",
    )

    respuesta = cliente_administrador.get(
        RUTAS["formatos-presentacion"],
        {"buscar": "Galón"},
    )

    assert respuesta.json()["count"] == 1
    assert respuesta.json()["results"][0]["unidad_medida_nombre"] == "Galón"


@pytest.mark.django_db
def test_abreviatura_duplicada_inactiva_sugiere_reactivar(cliente_administrador):
    creado = cliente_administrador.post(
        RUTAS["unidades-medida"],
        {"nombre": "Mililitro Duplicado", "abreviatura": "mldup"},
        format="json",
    ).json()
    cliente_administrador.patch(
        f"{RUTAS['unidades-medida']}{creado['id']}/",
        {"activo": False},
        format="json",
    )

    respuesta = cliente_administrador.post(
        RUTAS["unidades-medida"],
        {"nombre": "Mililitro Nuevo", "abreviatura": "mldup"},
        format="json",
    )

    assert respuesta.status_code == 400
    mensajes = " ".join(_mensajes(respuesta.json()["error"]["detalles"]))
    assert "inactivo" in mensajes
    assert "reactivar" in mensajes


@pytest.mark.parametrize("contenido", ["0", "-1"])
@pytest.mark.django_db
def test_formato_exige_contenido_positivo(contenido, cliente_administrador, unidad):
    respuesta = cliente_administrador.post(
        RUTAS["formatos-presentacion"],
        {"nombre": "Formato Inválido", "unidad_medida": unidad.pk, "contenido": contenido},
        format="json",
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "validacion"
    assert "contenido" in respuesta.json()["error"]["detalles"]
