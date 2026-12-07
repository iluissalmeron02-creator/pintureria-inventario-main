import pytest
from django.contrib.auth import get_user_model


def test_usuario_es_el_modelo_de_autenticacion():
    assert get_user_model()._meta.label == "usuarios.Usuario"


@pytest.mark.django_db
def test_crear_usuario_con_password_hasheado():
    Usuario = get_user_model()

    usuario = Usuario.objects.create_user(
        username="vendedor",
        password="clave-segura-123",
    )

    assert usuario.check_password("clave-segura-123")
    assert usuario.is_active
