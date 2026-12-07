from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group


def crear_usuario(username, rol=None, *, superusuario=False, **datos):
    Usuario = get_user_model()
    usuario = Usuario.objects.create_user(
        username=username,
        password="clave-segura-123",
        is_superuser=superusuario,
        is_staff=superusuario,
        **datos,
    )
    if rol is not None:
        grupo, _ = Group.objects.get_or_create(name=rol)
        usuario.groups.add(grupo)
    return usuario
