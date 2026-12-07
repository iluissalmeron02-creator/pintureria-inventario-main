from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from catalogo.models import Categoria
from comun.admin import AuditoriaAdminMixin


class AdminBase:
    def save_model(self, request, obj, form, change):
        pass


class AdminPrueba(AuditoriaAdminMixin, AdminBase):
    pass


@pytest.mark.django_db
def test_crear_sin_actor_falla(usuario):
    with pytest.raises(IntegrityError), transaction.atomic():
        Categoria.objects.create(nombre="Sin actor")


@pytest.mark.django_db
def test_genera_los_timestamps(usuario):
    categoria = Categoria.objects.create(
        nombre="Con auditoría",
        creado_por=usuario,
        actualizado_por=usuario,
    )

    assert categoria.creado_en is not None
    assert categoria.actualizado_en is not None


def test_los_actores_no_son_editables():
    assert Categoria._meta.get_field("creado_por").editable is False
    assert Categoria._meta.get_field("actualizado_por").editable is False


@pytest.mark.django_db
def test_mixin_asigna_actores_al_crear(usuario):
    categoria = Categoria(nombre="Nueva")
    request = SimpleNamespace(user=usuario)

    AdminPrueba().save_model(request, categoria, None, change=False)

    assert categoria.creado_por == usuario
    assert categoria.actualizado_por == usuario


@pytest.mark.django_db
def test_mixin_conserva_creador_y_actualiza_editor(usuario):
    otro_usuario = get_user_model().objects.create_user(
        username="editor",
        password="clave-segura-123",
    )
    categoria = Categoria(
        nombre="Existente",
        creado_por=usuario,
        actualizado_por=usuario,
    )
    request = SimpleNamespace(user=otro_usuario)

    AdminPrueba().save_model(request, categoria, None, change=True)

    assert categoria.creado_por == usuario
    assert categoria.actualizado_por == otro_usuario
