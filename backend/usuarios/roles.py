"""Roles del MVP y comprobaciones de permisos reutilizables."""

ADMINISTRADOR = "Administrador"
VENDEDOR = "Vendedor"
ALMACENISTA = "Almacenista"

ROLES = (ADMINISTRADOR, VENDEDOR, ALMACENISTA)


def tiene_rol(usuario, *roles: str) -> bool:
    """Indica si el usuario tiene alguno de los roles indicados.

    Un superusuario siempre pasa, aunque no pertenezca al grupo.
    """
    if usuario is None or getattr(usuario, "pk", None) is None:
        return False

    if getattr(usuario, "is_superuser", False):
        return True

    if not roles:
        return False

    return usuario.groups.filter(name__in=roles).exists()


def es_administrador(usuario) -> bool:
    return tiene_rol(usuario, ADMINISTRADOR)


def puede_vender(usuario) -> bool:
    return tiene_rol(usuario, ADMINISTRADOR, VENDEDOR)


def puede_ver_costos(usuario) -> bool:
    """Solo Administrador y Almacenista pueden consultar costos."""
    return tiene_rol(usuario, ADMINISTRADOR, ALMACENISTA)
