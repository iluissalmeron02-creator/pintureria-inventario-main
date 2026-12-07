"""Rutas de la API del MVP."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from catalogo.views import (
    AcabadoViewSet,
    CategoriaViewSet,
    ColorViewSet,
    FormatoPresentacionViewSet,
    MarcaViewSet,
    PresentacionViewSet,
    ProductoViewSet,
    UnidadMedidaViewSet,
)
from compras.views import CompraViewSet, ProveedorViewSet
from config.views import salud
from inventario.views import AjusteInventarioViewSet, MovimientoInventarioViewSet
from usuarios.views import UsuarioViewSet, logout, me
from ventas.views import VentaViewSet

router = DefaultRouter()
router.register("categorias", CategoriaViewSet, basename="categoria")
router.register("marcas", MarcaViewSet, basename="marca")
router.register("unidades-medida", UnidadMedidaViewSet, basename="unidad-medida")
router.register("colores", ColorViewSet, basename="color")
router.register("acabados", AcabadoViewSet, basename="acabado")
router.register(
    "formatos-presentacion",
    FormatoPresentacionViewSet,
    basename="formato-presentacion",
)
router.register("productos", ProductoViewSet, basename="producto")
router.register("presentaciones", PresentacionViewSet, basename="presentacion")
router.register(
    "inventario/movimientos",
    MovimientoInventarioViewSet,
    basename="movimiento-inventario",
)
router.register("inventario/ajustes", AjusteInventarioViewSet, basename="ajuste-inventario")
router.register("usuarios", UsuarioViewSet, basename="usuario")
router.register("ventas", VentaViewSet, basename="venta")
router.register("proveedores", ProveedorViewSet, basename="proveedor")
router.register("compras", CompraViewSet, basename="compra")

urlpatterns = [
    path("salud/", salud, name="salud"),
    path("auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", me, name="auth_me"),
    path("auth/logout/", logout, name="auth_logout"),
    path("", include(router.urls)),
]
