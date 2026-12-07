"""Permisos DRF basados en los roles del MVP."""

from rest_framework.permissions import BasePermission

from usuarios.roles import (
    ADMINISTRADOR,
    ALMACENISTA,
    VENDEDOR,
    es_administrador,
    puede_vender,
    tiene_rol,
)


class EsAdministrador(BasePermission):
    """Permite el acceso solo al rol Administrador o a un superusuario."""

    message = "Solo el Administrador puede realizar esta operación."

    def has_permission(self, request, view) -> bool:
        return es_administrador(request.user)


class EsAdministradorOAlmacenista(BasePermission):
    """Permite el acceso al Administrador y al Almacenista."""

    message = "Solo el Administrador o el Almacenista pueden realizar esta operación."

    def has_permission(self, request, view) -> bool:
        return tiene_rol(request.user, ADMINISTRADOR, ALMACENISTA)


class PuedeConsultarCatalogo(BasePermission):
    """Permite consultar el catálogo a los tres roles operativos."""

    message = "El usuario no tiene permiso para consultar el catálogo."

    def has_permission(self, request, view) -> bool:
        return tiene_rol(request.user, ADMINISTRADOR, ALMACENISTA, VENDEDOR)


class PuedeVender(BasePermission):
    """Permite registrar ventas al Administrador y al Vendedor."""

    message = "El usuario no tiene permiso para registrar ventas."

    def has_permission(self, request, view) -> bool:
        return puede_vender(request.user)
