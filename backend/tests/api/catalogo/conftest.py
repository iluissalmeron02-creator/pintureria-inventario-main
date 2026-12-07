import pytest
from rest_framework.test import APIClient


def _cliente(usuario):
    cliente = APIClient()
    cliente.force_authenticate(usuario)
    return cliente


@pytest.fixture
def cliente_administrador(usuario_administrador):
    return _cliente(usuario_administrador)


@pytest.fixture
def cliente_almacenista(usuario_almacenista):
    return _cliente(usuario_almacenista)


@pytest.fixture
def cliente_vendedor(usuario_vendedor):
    return _cliente(usuario_vendedor)


@pytest.fixture
def cliente_sin_rol(usuario_sin_rol):
    return _cliente(usuario_sin_rol)


@pytest.fixture
def objetos_catalogo(
    categoria,
    marca,
    unidad,
    color,
    acabado,
    formato,
    producto,
    presentacion,
):
    return {
        "categorias": categoria,
        "marcas": marca,
        "unidades-medida": unidad,
        "colores": color,
        "acabados": acabado,
        "formatos-presentacion": formato,
        "productos": producto,
        "presentaciones": presentacion,
    }


@pytest.fixture
def payloads_catalogo(categoria, marca, unidad, producto, otro_formato):
    return {
        "categorias": {"nombre": "Categoría API"},
        "marcas": {"nombre": "Marca API"},
        "unidades-medida": {"nombre": "Mililitro API", "abreviatura": "mlapi"},
        "colores": {"nombre": "Rojo API"},
        "acabados": {"nombre": "Brillante API"},
        "formatos-presentacion": {
            "nombre": "Cuñete API",
            "unidad_medida": unidad.pk,
            "contenido": "18.900",
        },
        "productos": {
            "nombre": "Producto API",
            "categoria": categoria.pk,
            "marca": marca.pk,
        },
        "presentaciones": {
            "producto": producto.pk,
            "formato_presentacion": otro_formato.pk,
            "sku": "SKU-API-001",
            "precio_venta": "12.00",
        },
    }
