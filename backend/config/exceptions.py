"""Formato uniforme de errores para todos los endpoints de la API."""

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler
from rest_framework_simplejwt.exceptions import InvalidToken

CODIGOS_POR_EXCEPCION = (
    (exceptions.NotAuthenticated, "no_autenticado", "Debes iniciar sesión."),
    (InvalidToken, "token_invalido", "El token no es válido o expiró."),
    (
        exceptions.AuthenticationFailed,
        "credenciales_invalidas",
        "Usuario o contraseña incorrectos.",
    ),
    (
        exceptions.PermissionDenied,
        "sin_permiso",
        "No tienes permiso para realizar esta operación.",
    ),
    (exceptions.NotFound, "no_encontrado", "El recurso solicitado no existe."),
    (
        exceptions.MethodNotAllowed,
        "metodo_no_permitido",
        "El método HTTP no está permitido para este recurso.",
    ),
    (
        exceptions.Throttled,
        "demasiadas_solicitudes",
        "Demasiadas solicitudes. Inténtalo de nuevo más tarde.",
    ),
    (exceptions.ValidationError, "validacion", "Los datos enviados no son válidos."),
    (
        exceptions.ParseError,
        "datos_invalidos",
        "El cuerpo de la solicitud no es válido.",
    ),
    (
        exceptions.UnsupportedMediaType,
        "tipo_contenido_no_soportado",
        "El tipo de contenido de la solicitud no es compatible.",
    ),
)


def _serializar_detalle(valor):
    if isinstance(valor, dict):
        return {str(clave): _serializar_detalle(contenido) for clave, contenido in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_serializar_detalle(contenido) for contenido in valor]
    return str(valor)


def _detalles_como_listas(valor):
    if isinstance(valor, dict):
        return {str(clave): _detalles_como_listas(contenido) for clave, contenido in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [
            (
                _detalles_como_listas(contenido)
                if isinstance(contenido, (dict, list, tuple))
                else str(contenido)
            )
            for contenido in valor
        ]
    return [str(valor)]


def _detalles_de(exc) -> dict | None:
    if isinstance(exc, DjangoValidationError):
        if hasattr(exc, "message_dict"):
            return _serializar_detalle(exc.message_dict)
        return {"general": _serializar_detalle(exc.messages)}

    detalle = getattr(exc, "detail", None)
    if isinstance(detalle, dict):
        return _serializar_detalle(detalle)
    if isinstance(detalle, (list, tuple)):
        return {"general": _serializar_detalle(detalle)}
    return None


def _respuesta(
    *,
    codigo: str,
    mensaje: str,
    status_code: int,
    detalles: dict | None = None,
    headers=None,
) -> Response:
    cuerpo = {"error": {"codigo": codigo, "mensaje": mensaje}}
    if detalles:
        cuerpo["error"]["detalles"] = _detalles_como_listas(detalles)
    return Response(cuerpo, status=status_code, headers=headers)


def _mapear_excepcion(exc) -> tuple[str, str]:
    for clase, codigo, mensaje in CODIGOS_POR_EXCEPCION:
        if isinstance(exc, clase):
            return codigo, mensaje
    return "error_api", "No se pudo completar la solicitud."


def manejador_excepciones(exc, context) -> Response:
    """Convierte cualquier excepción de la API al formato ``{"error": {...}}``."""
    if isinstance(exc, DjangoValidationError):
        return _respuesta(
            codigo="validacion",
            mensaje="Los datos enviados no son válidos.",
            status_code=status.HTTP_400_BAD_REQUEST,
            detalles=_detalles_de(exc),
        )

    if isinstance(exc, DjangoPermissionDenied):
        return _respuesta(
            codigo="sin_permiso",
            mensaje=str(exc) or "No tienes permiso para realizar esta operación.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    if isinstance(exc, Http404):
        return _respuesta(
            codigo="no_encontrado",
            mensaje="El recurso solicitado no existe.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    respuesta_drf = drf_exception_handler(exc, context)
    headers = respuesta_drf.headers if respuesta_drf is not None else None
    detalles = getattr(exc, "detalles", None) or _detalles_de(exc)

    codigo_personalizado = getattr(exc, "codigo", None)
    if codigo_personalizado:
        return _respuesta(
            codigo=codigo_personalizado,
            mensaje=getattr(exc, "mensaje", None) or "No se pudo completar la solicitud.",
            status_code=respuesta_drf.status_code if respuesta_drf else status.HTTP_400_BAD_REQUEST,
            detalles=detalles,
            headers=headers,
        )

    if respuesta_drf is None:
        return _respuesta(
            codigo="error_interno",
            mensaje="Ocurrió un error inesperado. Inténtalo de nuevo.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    codigo, mensaje = _mapear_excepcion(exc)
    return _respuesta(
        codigo=codigo,
        mensaje=mensaje,
        status_code=respuesta_drf.status_code,
        detalles=detalles,
        headers=headers,
    )
