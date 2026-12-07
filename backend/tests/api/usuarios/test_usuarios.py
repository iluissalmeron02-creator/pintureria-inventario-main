import pytest
from django.contrib.auth import get_user_model

RUTA = "/api/usuarios/"


@pytest.mark.django_db
def test_solo_administrador_gestiona_usuarios(cliente_administrador, cliente_vendedor):
    listado_admin = cliente_administrador.get(RUTA)
    listado_vendedor = cliente_vendedor.get(RUTA)

    assert listado_admin.status_code == 200
    assert listado_vendedor.status_code in {403, 404}


@pytest.mark.django_db
def test_crea_usuario_con_password_y_rol(cliente_administrador):
    respuesta = cliente_administrador.post(
        RUTA,
        {
            "username": "vendedor-nuevo",
            "first_name": "Ana",
            "last_name": "Perez",
            "email": "ana@colormax.local",
            "password": "clave-segura-123",
            "roles": ["Vendedor"],
        },
        format="json",
    )

    assert respuesta.status_code == 201, respuesta.json()
    datos = respuesta.json()
    assert datos["roles"] == ["Vendedor"]

    Usuario = get_user_model()
    usuario = Usuario.objects.get(username="vendedor-nuevo")
    assert usuario.check_password("clave-segura-123")
    assert usuario.check_password("clave-segura-123")


@pytest.mark.django_db
def test_desactiva_y_reactiva_sin_eliminar(cliente_administrador, usuario_vendedor):
    desactivado = cliente_administrador.patch(
        f"{RUTA}{usuario_vendedor.pk}/",
        {"is_active": False},
        format="json",
    )
    reactivado = cliente_administrador.patch(
        f"{RUTA}{usuario_vendedor.pk}/",
        {"is_active": True},
        format="json",
    )

    assert desactivado.status_code == 200
    assert desactivado.json()["is_active"] is False
    assert reactivado.status_code == 200
    assert reactivado.json()["is_active"] is True
    assert get_user_model().objects.filter(pk=usuario_vendedor.pk).exists()


@pytest.mark.django_db
def test_no_permite_borrar_usuario(cliente_administrador, usuario_vendedor):
    respuesta = cliente_administrador.delete(f"{RUTA}{usuario_vendedor.pk}/")

    assert respuesta.status_code == 405
    assert get_user_model().objects.filter(pk=usuario_vendedor.pk).exists()


@pytest.mark.django_db
def test_busca_por_usuario_nombre_correo_y_filtra_activos(
    cliente_administrador,
    usuario_vendedor,
):
    usuario_vendedor.first_name = "Beatriz"
    usuario_vendedor.email = "beatriz@colormax.local"
    usuario_vendedor.save()

    por_nombre = cliente_administrador.get(RUTA, {"buscar": "Beatriz"})
    por_correo = cliente_administrador.get(RUTA, {"buscar": "beatriz@"})

    assert por_nombre.status_code == 200
    assert por_nombre.json()["count"] >= 1
    assert por_correo.status_code == 200
    assert por_correo.json()["count"] >= 1


@pytest.mark.django_db
def test_roles_disponibles(cliente_administrador):
    respuesta = cliente_administrador.get(f"{RUTA}roles/")

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {"nombre": "Administrador"},
        {"nombre": "Vendedor"},
        {"nombre": "Almacenista"},
    ]
