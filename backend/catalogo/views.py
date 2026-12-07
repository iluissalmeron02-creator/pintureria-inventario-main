"""Endpoints del catálogo."""

from django.db.models import Q
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from catalogo.models import (
    Acabado,
    Categoria,
    Color,
    FormatoPresentacion,
    Marca,
    Producto,
    UnidadMedida,
)
from catalogo.querysets import presentaciones_con_stock
from catalogo.serializers import (
    AcabadoSerializer,
    CategoriaSerializer,
    ColorSerializer,
    FormatoPresentacionSerializer,
    MarcaSerializer,
    PresentacionSerializer,
    ProductoSerializer,
    UnidadMedidaSerializer,
)
from usuarios.permissions import EsAdministradorOAlmacenista, PuedeConsultarCatalogo
from usuarios.roles import puede_ver_costos


def _parametro_texto(query_params, nombre: str) -> str:
    return (query_params.get(nombre) or "").strip()


def _parametro_entero(query_params, nombre: str) -> int | None:
    valor = _parametro_texto(query_params, nombre)
    if not valor:
        return None

    try:
        numero = int(valor)
    except (TypeError, ValueError):
        raise ValidationError({nombre: ["Debe ser un número entero."]}) from None

    if numero < 1:
        raise ValidationError({nombre: ["Debe ser un número entero positivo."]})

    return numero


def _parametro_booleano(query_params, nombre: str) -> bool | None:
    valor = _parametro_texto(query_params, nombre).lower()
    if not valor:
        return None

    if valor in {"true", "1", "si", "sí"}:
        return True
    if valor in {"false", "0", "no"}:
        return False

    raise ValidationError({nombre: ["Debe ser true o false."]})


class CatalogoBaseViewSet(viewsets.ModelViewSet):
    """Base común: lectura para los roles operativos y escritura restringida."""

    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [IsAuthenticated(), PuedeConsultarCatalogo()]
        return [IsAuthenticated(), EsAdministradorOAlmacenista()]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["puede_ver_costos"] = puede_ver_costos(self.request.user)
        return context

    def obtener_instancia(self, pk):
        return self.queryset.model.objects.get(pk=pk)

    def perform_create(self, serializer):
        instancia = serializer.save(
            creado_por=self.request.user,
            actualizado_por=self.request.user,
        )
        serializer.instance = self.obtener_instancia(instancia.pk)

    def perform_update(self, serializer):
        instancia = serializer.save(actualizado_por=self.request.user)
        serializer.instance = self.obtener_instancia(instancia.pk)


class CatalogoListadoMixin:
    """Filtros y orden común para los listados del catálogo."""

    campos_busqueda = ("nombre",)
    orden = ("nombre", "id")

    def get_queryset(self):
        queryset = self.queryset.order_by(*self.orden)

        buscar = _parametro_texto(self.request.query_params, "buscar")
        if buscar:
            filtro = Q()
            for campo in self.campos_busqueda:
                filtro |= Q(**{f"{campo}__icontains": buscar})
            queryset = queryset.filter(filtro)

        activo = _parametro_booleano(self.request.query_params, "activo")
        if activo is not None:
            queryset = queryset.filter(activo=activo)

        return queryset


class CategoriaViewSet(CatalogoListadoMixin, CatalogoBaseViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer


class MarcaViewSet(CatalogoListadoMixin, CatalogoBaseViewSet):
    queryset = Marca.objects.all()
    serializer_class = MarcaSerializer


class UnidadMedidaViewSet(CatalogoListadoMixin, CatalogoBaseViewSet):
    queryset = UnidadMedida.objects.all()
    serializer_class = UnidadMedidaSerializer
    campos_busqueda = ("nombre", "abreviatura")


class ColorViewSet(CatalogoListadoMixin, CatalogoBaseViewSet):
    queryset = Color.objects.all()
    serializer_class = ColorSerializer


class AcabadoViewSet(CatalogoListadoMixin, CatalogoBaseViewSet):
    queryset = Acabado.objects.all()
    serializer_class = AcabadoSerializer


class FormatoPresentacionViewSet(CatalogoListadoMixin, CatalogoBaseViewSet):
    queryset = FormatoPresentacion.objects.select_related("unidad_medida")
    serializer_class = FormatoPresentacionSerializer
    campos_busqueda = ("nombre", "unidad_medida__nombre")


class ProductoViewSet(CatalogoListadoMixin, CatalogoBaseViewSet):
    queryset = Producto.objects.select_related("categoria", "marca", "color", "acabado")
    serializer_class = ProductoSerializer
    campos_busqueda = ("nombre", "categoria__nombre", "marca__nombre")

    def get_queryset(self):
        queryset = super().get_queryset()

        categoria = _parametro_entero(self.request.query_params, "categoria")
        if categoria is not None:
            queryset = queryset.filter(categoria_id=categoria)

        marca = _parametro_entero(self.request.query_params, "marca")
        if marca is not None:
            queryset = queryset.filter(marca_id=marca)

        return queryset


class PresentacionViewSet(CatalogoListadoMixin, CatalogoBaseViewSet):
    queryset = presentaciones_con_stock()
    serializer_class = PresentacionSerializer
    campos_busqueda = (
        "producto__nombre",
        "sku",
        "codigo_barras",
        "producto__categoria__nombre",
        "producto__marca__nombre",
    )
    orden = ("producto__nombre", "formato_presentacion__nombre", "id")

    def obtener_instancia(self, pk):
        return presentaciones_con_stock().get(pk=pk)

    def get_queryset(self):
        queryset = super().get_queryset()

        filtros = (
            ("categoria", "producto__categoria_id"),
            ("marca", "producto__marca_id"),
            ("producto", "producto_id"),
        )
        for parametro, campo in filtros:
            valor = _parametro_entero(self.request.query_params, parametro)
            if valor is not None:
                queryset = queryset.filter(**{campo: valor})

        bajo_stock = _parametro_booleano(self.request.query_params, "bajo_stock")
        if bajo_stock is not None:
            queryset = queryset.filter(bajo_stock=bajo_stock)

        return queryset
