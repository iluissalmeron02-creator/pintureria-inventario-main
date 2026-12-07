from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from usuarios.models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (
            "Auditoría",
            {
                "fields": (
                    "actualizado_en",
                    "creado_por",
                    "actualizado_por",
                ),
            },
        ),
    )
    readonly_fields = ("actualizado_en",)
    list_display = ("username", "email", "first_name", "last_name", "is_active", "is_staff")
