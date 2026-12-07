from django.contrib import admin

from comun.models import Configuracion
from usuarios.roles import es_administrador


class AuditoriaAdminMixin:
    """Asigna el usuario autenticado a los campos de auditoría."""

    def save_model(self, request, obj, form, change):
        if not change or obj.creado_por_id is None:
            obj.creado_por = request.user
        obj.actualizado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(Configuracion)
class ConfiguracionAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "descuento_maximo_vendedor",
        "actualizado_por",
        "actualizado_en",
    )
    readonly_fields = ("id", "creado_en", "actualizado_en")

    def has_add_permission(self, request):
        return es_administrador(request.user) and not Configuracion.objects.exists()

    def has_change_permission(self, request, obj=None):
        return es_administrador(request.user)

    def has_delete_permission(self, request, obj=None):
        return False
