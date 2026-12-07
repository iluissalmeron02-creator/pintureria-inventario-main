from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponseRedirect
from django.shortcuts import redirect, render
from django.urls import path, reverse

from comun.admin import AuditoriaAdminMixin
from usuarios.roles import es_administrador
from ventas.models import DetalleVenta, MetodoPago, TasaCambio, Venta
from ventas.services import anular_venta


class RegistroSoloLecturaAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MetodoPago)
class MetodoPagoAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = ("nombre", "creado_en", "actualizado_en")
    search_fields = ("nombre",)
    readonly_fields = ("creado_en", "actualizado_en")


@admin.register(TasaCambio)
class TasaCambioAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = ("fecha", "valor", "actualizado_por", "actualizado_en")
    list_filter = ("fecha",)
    search_fields = ("fecha",)
    readonly_fields = ("creado_en", "actualizado_en")

    def has_add_permission(self, request):
        return es_administrador(request.user)

    def has_change_permission(self, request, obj=None):
        return es_administrador(request.user)

    def has_delete_permission(self, request, obj=None):
        return False


class DetalleVentaInline(admin.TabularInline):
    model = DetalleVenta
    extra = 0
    can_delete = False
    readonly_fields = (
        "presentacion",
        "cantidad",
        "precio_unitario",
        "subtotal",
        "creado_en",
        "actualizado_en",
    )

    def has_add_permission(self, request, obj=None):
        return False

    @admin.display(description="Subtotal")
    def subtotal(self, obj):
        return obj.subtotal


class EstadoVentaFilter(admin.SimpleListFilter):
    title = "estado"
    parameter_name = "estado"

    def lookups(self, request, model_admin):
        return (("vigente", "Vigente"), ("anulada", "Anulada"))

    def queryset(self, request, queryset):
        if self.value() == "vigente":
            return queryset.filter(anulada_en__isnull=True)
        if self.value() == "anulada":
            return queryset.filter(anulada_en__isnull=False)
        return queryset


@admin.register(Venta)
class VentaAdmin(RegistroSoloLecturaAdmin):
    list_display = (
        "numero",
        "creado_en",
        "metodo_pago",
        "estado",
        "total_usd",
        "total_ves",
        "creado_por",
    )
    list_filter = (EstadoVentaFilter, "creado_en", "metodo_pago")
    list_select_related = ("metodo_pago", "creado_por")
    search_fields = (
        "numero",
        "uuid",
        "creado_por__username",
        "creado_por__first_name",
        "creado_por__last_name",
    )
    readonly_fields = (
        "numero",
        "uuid",
        "metodo_pago",
        "tasa_cambio",
        "descuento_porcentaje",
        "subtotal",
        "descuento_monto",
        "total_usd",
        "total_ves",
        "anulada_en",
        "motivo_anulacion",
        "anulada_por",
        "creado_en",
        "actualizado_en",
        "creado_por",
        "actualizado_por",
    )
    inlines = (DetalleVentaInline,)
    actions = ("anular_ventas",)

    def get_urls(self):
        urls = super().get_urls()
        personalizadas = [
            path(
                "anular/",
                self.admin_site.admin_view(self.anular_view),
                name="ventas_venta_anular",
            )
        ]
        return personalizadas + urls

    @admin.display(description="Estado", boolean=False)
    def estado(self, obj):
        return "Anulada" if obj.esta_anulada else "Vigente"

    @admin.display(description="Total USD")
    def total_usd(self, obj):
        return obj.total_usd

    @admin.display(description="Total Bs")
    def total_ves(self, obj):
        return obj.total_ves

    @admin.action(description="Anular ventas seleccionadas")
    def anular_ventas(self, request, queryset):
        if not es_administrador(request.user):
            self.message_user(
                request,
                "Solo el Administrador puede anular ventas.",
                level=messages.ERROR,
            )
            return None

        ids = list(queryset.values_list("pk", flat=True))
        if not ids:
            self.message_user(request, "No se seleccionaron ventas.", level=messages.WARNING)
            return None

        url = reverse("admin:ventas_venta_anular")
        return HttpResponseRedirect(f"{url}?ids={','.join(str(pk) for pk in ids)}")

    def anular_view(self, request):
        if not es_administrador(request.user):
            self.message_user(
                request,
                "Solo el Administrador puede anular ventas.",
                level=messages.ERROR,
            )
            return redirect("admin:ventas_venta_changelist")

        if request.method == "POST":
            ids = [
                int(valor)
                for valor in request.POST.get("ids", "").split(",")
                if valor.strip().isdigit()
            ]
            motivo = request.POST.get("motivo", "")
            anuladas = 0

            for venta in Venta.objects.filter(pk__in=ids):
                try:
                    anular_venta(venta=venta, motivo=motivo, usuario=request.user)
                except (PermissionDenied, ValidationError) as error:
                    detalle = getattr(error, "messages", [str(error)])
                    self.message_user(
                        request,
                        f"Venta {venta.numero}: {'; '.join(detalle)}",
                        level=messages.ERROR,
                    )
                else:
                    anuladas += 1

            if anuladas:
                self.message_user(
                    request,
                    f"{anuladas} venta(s) anulada(s).",
                    level=messages.SUCCESS,
                )

            return redirect("admin:ventas_venta_changelist")

        ids = [
            int(valor) for valor in request.GET.get("ids", "").split(",") if valor.strip().isdigit()
        ]
        ventas = Venta.objects.filter(pk__in=ids).order_by("numero")
        context = {
            **self.admin_site.each_context(request),
            "title": "Anular ventas",
            "opts": self.model._meta,
            "ids": ",".join(str(pk) for pk in ids),
            "ventas": ventas,
        }
        return render(request, "admin/ventas/anular_ventas.html", context)


@admin.register(DetalleVenta)
class DetalleVentaAdmin(RegistroSoloLecturaAdmin):
    list_display = (
        "venta",
        "presentacion",
        "cantidad",
        "precio_unitario",
        "subtotal",
    )
    list_select_related = ("venta", "presentacion")
    search_fields = (
        "venta__numero",
        "presentacion__sku",
        "presentacion__producto__nombre",
    )

    @admin.display(description="Subtotal")
    def subtotal(self, obj):
        return obj.subtotal
