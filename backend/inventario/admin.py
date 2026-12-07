from django.contrib import admin

from inventario.models import AjusteInventario, MovimientoInventario


class RegistroInventarioAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AjusteInventario)
class AjusteInventarioAdmin(RegistroInventarioAdmin):
    list_display = (
        "id",
        "presentacion",
        "tipo",
        "cantidad",
        "motivo",
        "creado_por",
        "creado_en",
    )
    list_filter = ("tipo", "creado_en")
    list_select_related = ("presentacion", "creado_por")
    search_fields = ("presentacion__sku", "presentacion__producto__nombre", "motivo")


@admin.register(MovimientoInventario)
class MovimientoInventarioAdmin(RegistroInventarioAdmin):
    list_display = (
        "id",
        "creado_en",
        "presentacion",
        "tipo",
        "cantidad",
        "saldo_anterior",
        "saldo_resultante",
        "creado_por",
    )
    list_filter = ("tipo", "creado_en")
    list_select_related = ("presentacion", "creado_por")
    search_fields = ("presentacion__sku", "presentacion__producto__nombre")
