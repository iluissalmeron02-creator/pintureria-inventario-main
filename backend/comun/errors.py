"""Errores de negocio con códigos estables para el frontend."""

from rest_framework import exceptions


class ErrorNegocio(exceptions.APIException):
    """Error controlado de una regla de negocio.

    El frontend puede reaccionar al atributo ``codigo`` sin depender del texto
    del mensaje. Ejemplo de uso futuro: ``codigo="stock_insuficiente"``.
    """

    status_code = 400
    codigo_por_defecto = "error_negocio"

    def __init__(self, mensaje: str, *, codigo: str | None = None, detalles=None, status_code=None):
        self.codigo = codigo or self.codigo_por_defecto
        self.mensaje = mensaje
        self.detalles = detalles
        if status_code is not None:
            self.status_code = status_code
        super().__init__(detail=mensaje, code=self.codigo)
