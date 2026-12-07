from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import exceptions

from comun.errors import ErrorNegocio
from config.exceptions import _detalles_como_listas, manejador_excepciones


def test_detalle_suelto_se_convierta_en_lista():
    assert _detalles_como_listas("La cantidad debe ser mayor que cero.") == [
        "La cantidad debe ser mayor que cero."
    ]


def test_detalle_en_lista_se_conserva():
    assert _detalles_como_listas(["La cantidad debe ser mayor que cero."]) == [
        "La cantidad debe ser mayor que cero."
    ]


def test_detalle_anidado_se_normaliza():
    detalle = {"ajuste": {"motivo": "obligatorio"}}
    assert _detalles_como_listas(detalle) == {"ajuste": {"motivo": ["obligatorio"]}}


def test_detalle_no_textual_se_convierta_en_lista_con_texto():
    assert _detalles_como_listas({"cantidad": 3}) == {"cantidad": ["3"]}


def test_error_de_negocio_conserva_su_codigo():
    error = ErrorNegocio(
        "No hay existencia suficiente.",
        codigo="stock_insuficiente",
        detalles={"presentacion": "SKU-001"},
    )

    respuesta = manejador_excepciones(error, {})

    assert respuesta.status_code == 400
    assert respuesta.data == {
        "error": {
            "codigo": "stock_insuficiente",
            "mensaje": "No hay existencia suficiente.",
            "detalles": {"presentacion": ["SKU-001"]},
        }
    }


def test_validation_error_de_django_se_traduce():
    error = DjangoValidationError({"cantidad": ["La cantidad debe ser mayor que cero."]})

    respuesta = manejador_excepciones(error, {})

    assert respuesta.status_code == 400
    assert respuesta.data["error"]["codigo"] == "validacion"
    assert respuesta.data["error"]["detalles"] == {
        "cantidad": ["La cantidad debe ser mayor que cero."]
    }


def test_error_no_controlado_no_expone_detalles_internos():
    respuesta = manejador_excepciones(ValueError("fallo interno"), {})

    assert respuesta.status_code == 500
    assert respuesta.data["error"]["codigo"] == "error_interno"
    assert "fallo interno" not in respuesta.data["error"]["mensaje"]


def test_permiso_denegado_de_drf():
    respuesta = manejador_excepciones(exceptions.PermissionDenied(), {})

    assert respuesta.status_code == 403
    assert respuesta.data["error"]["codigo"] == "sin_permiso"


def test_error_de_validacion_y_error_de_negocio_devuelven_detalles_en_lista():
    error_validacion = exceptions.ValidationError(
        {"cantidad": ["La cantidad debe ser mayor que cero."]}
    )
    respuesta_validacion = manejador_excepciones(error_validacion, {})

    assert respuesta_validacion.status_code == 400
    assert respuesta_validacion.data["error"]["codigo"] == "validacion"
    assert respuesta_validacion.data["error"]["detalles"] == {
        "cantidad": ["La cantidad debe ser mayor que cero."]
    }

    error_negocio = ErrorNegocio(
        "No hay existencia suficiente.",
        codigo="stock_insuficiente",
        detalles={"presentacion": "SKU-001"},
    )
    respuesta_negocio = manejador_excepciones(error_negocio, {})

    assert respuesta_negocio.status_code == 400
    assert respuesta_negocio.data["error"]["codigo"] == "stock_insuficiente"
    assert respuesta_negocio.data["error"]["detalles"] == {"presentacion": ["SKU-001"]}
