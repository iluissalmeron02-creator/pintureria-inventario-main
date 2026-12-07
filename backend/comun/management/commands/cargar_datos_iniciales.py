from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from comun.models import Configuracion
from usuarios.roles import ADMINISTRADOR, ALMACENISTA, VENDEDOR
from ventas.models import MetodoPago

METODOS_PAGO_INICIALES = (
    "Efectivo USD",
    "Efectivo Bs",
    "Transferencia",
    "Pago móvil",
    "Punto de venta",
)


class Command(BaseCommand):
    help = "Carga los grupos, métodos de pago y configuración iniciales del MVP."

    def add_arguments(self, parser):
        parser.add_argument(
            "--usuario",
            help="Nombre de usuario que se usará como actor de auditoría.",
        )

    def handle(self, *args, **options):
        Usuario = get_user_model()
        nombre_usuario = options.get("usuario")

        if nombre_usuario:
            usuario = Usuario.objects.filter(username=nombre_usuario, is_active=True).first()
            if usuario is None:
                raise CommandError(f"No existe un usuario activo con el nombre '{nombre_usuario}'.")
        else:
            usuario = (
                Usuario.objects.filter(is_superuser=True, is_active=True).order_by("pk").first()
            )
            if usuario is None:
                raise CommandError(
                    "No hay ningún superusuario activo. Indica un usuario con --usuario."
                )

        with transaction.atomic():
            for nombre in (ADMINISTRADOR, VENDEDOR, ALMACENISTA):
                Group.objects.get_or_create(name=nombre)

            for nombre in METODOS_PAGO_INICIALES:
                MetodoPago.objects.get_or_create(
                    nombre=nombre,
                    defaults={
                        "creado_por": usuario,
                        "actualizado_por": usuario,
                    },
                )

            Configuracion.objects.get_or_create(
                pk=1,
                defaults={
                    "descuento_maximo_vendedor": Decimal("5.00"),
                    "creado_por": usuario,
                    "actualizado_por": usuario,
                },
            )

        self.stdout.write(self.style.SUCCESS("Datos iniciales cargados correctamente."))
