from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from compras.models import Compra, DetalleCompra, Proveedor
from compras.services import confirmar_compra
from comun.admin import AuditoriaAdminMixin


class RegistroSoloLecturaAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Proveedor)
class ProveedorAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = ("nombre", "rif", "contacto_nombre", "telefono", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre", "rif", "contacto_nombre")
    readonly_fields = ("creado_en", "actualizado_en")


class DetalleCompraInline(admin.TabularInline):
    model = DetalleCompra
    extra = 0
    can_delete = False
    readonly_fields = (
        "presentacion",
        "cantidad",
        "costo_unitario",
        "creado_en",
        "actualizado_en",
    )

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Compra)
class CompraAdmin(RegistroSoloLecturaAdmin):
    list_display = (
        "numero_factura_proveedor",
        "proveedor",
        "fecha_documento",
        "confirmada",
        "total_compra",
        "creado_en",
    )
    list_filter = ("confirmada_en", "fecha_documento", "proveedor")
    list_select_related = ("proveedor",)
    search_fields = ("numero_factura_proveedor", "proveedor__nombre", "proveedor__rif")
    readonly_fields = ("creado_en", "actualizado_en", "confirmada_en")
    inlines = (DetalleCompraInline,)
    actions = ("confirmar_compras",)

    @admin.display(description="Confirmada", boolean=True)
    def confirmada(self, obj):
        return obj.esta_confirmada

    @admin.display(description="Total")
    def total_compra(self, obj):
        return obj.total

    @admin.action(description="Confirmar compras seleccionadas")
    def confirmar_compras(self, request, queryset):
        confirmadas = 0

        for compra in queryset:
            try:
                confirmar_compra(compra=compra, usuario=request.user)
            except ValidationError as error:
                self.message_user(
                    request,
                    f"Compra {compra}: {'; '.join(error.messages)}",
                    level=messages.ERROR,
                )
            else:
                confirmadas += 1

        if confirmadas:
            self.message_user(
                request,
                f"{confirmadas} compra(s) confirmada(s).",
                level=messages.SUCCESS,
            )


@admin.register(DetalleCompra)
class DetalleCompraAdmin(RegistroSoloLecturaAdmin):
    list_display = ("compra", "presentacion", "cantidad", "costo_unitario", "subtotal")
    list_select_related = ("compra", "presentacion")
    search_fields = (
        "compra__numero_factura_proveedor",
        "presentacion__sku",
        "presentacion__producto__nombre",
    )
