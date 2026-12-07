import pytest
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError

from comun.models import Configuracion
from ventas.models import MetodoPago


@pytest.mark.django_db
def test_carga_datos_iniciales_idempotente(superusuario):
    call_command("cargar_datos_iniciales")
    call_command("cargar_datos_iniciales")

    assert set(Group.objects.values_list("name", flat=True)) == {
        "Administrador",
        "Vendedor",
        "Almacenista",
    }
    assert MetodoPago.objects.count() == 5
    assert set(MetodoPago.objects.values_list("nombre", flat=True)) == {
        "Efectivo USD",
        "Efectivo Bs",
        "Transferencia",
        "Pago móvil",
        "Punto de venta",
    }

    configuracion = Configuracion.objects.get(pk=1)
    assert configuracion.descuento_maximo_vendedor == 5
    assert configuracion.creado_por == superusuario
    assert configuracion.actualizado_por == superusuario


@pytest.mark.django_db
def test_carga_datos_iniciales_con_usuario(usuario_administrador):
    call_command("cargar_datos_iniciales", usuario="admin")

    assert Configuracion.objects.get(pk=1).creado_por == usuario_administrador
    assert MetodoPago.objects.first().creado_por == usuario_administrador


@pytest.mark.django_db
def test_carga_datos_iniciales_sin_usuario_valido():
    with pytest.raises(CommandError):
        call_command("cargar_datos_iniciales")

    with pytest.raises(CommandError):
        call_command("cargar_datos_iniciales", usuario="no-existe")
