"""Endpoints de existencias, Kardex y ajustes."""

import re
from datetime import date, datetime, time, timedelta

from django.db.models import Q
from django.utils import timezone
from rest_framework import mixins, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from inventario.models import TIPOS_AJUSTE, TIPOS_MOVIMIENTO
from inventario.querysets import ajustes_con_origen, movimientos_con_origen
from inventario.serializers import AjusteInventarioSerializer, MovimientoInventarioSerializer
from usuarios.permissions import EsAdministradorOAlmacenista


def _texto(params, nombre):
    return (params.get(nombre) or "").strip()


def _entero_positivo(params, nombre):
    valor = _texto(params, nombre)
    if not valor:
        return None
    try:
        entero = int(valor)
    except ValueError:
        raise ValidationError({nombre: ["Debe ser un número entero positivo."]}) from None
    if entero < 1:
        raise ValidationError({nombre: ["Debe ser un número entero positivo."]})
    return entero


def _booleano(params, nombre):
    valor = _texto(params, nombre).lower()
    if not valor:
        return None
    if valor in {"true", "1", "si", "sí"}:
        return True
    if valor in {"false", "0", "no"}:
        return False
    raise ValidationError({nombre: ["Debe ser true o false."]})


def _fecha(params, nombre):
    valor = _texto(params, nombre)
    if not valor:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
        raise ValidationError({nombre: ["Usa una fecha válida con formato AAAA-MM-DD."]})
    try:
        return date.fromisoformat(valor)
    except ValueError:
        raise ValidationError({nombre: ["Usa una fecha válida con formato AAAA-MM-DD."]}) from None


def _filtrar_fechas(queryset, params):
    desde = _fecha(params, "fecha_desde")
    hasta = _fecha(params, "fecha_hasta")
    if desde and hasta and desde > hasta:
        raise ValidationError(
            {"fecha_hasta": ["La fecha hasta no puede ser anterior a fecha desde."]}
        )

    zona = timezone.get_default_timezone()
    if desde:
        inicio = timezone.make_aware(datetime.combine(desde, time.min), zona)
        queryset = queryset.filter(creado_en__gte=inicio)
    if hasta:
        dia_siguiente = hasta + timedelta(days=1)
        fin = timezone.make_aware(datetime.combine(dia_siguiente, time.min), zona)
        queryset = queryset.filter(creado_en__lt=fin)
    return queryset


def _filtrar_busqueda(queryset, buscar, campos):
    if not buscar:
        return queryset
    condicion = Q()
    for campo in campos:
        condicion |= Q(**{f"{campo}__icontains": buscar})
    return queryset.filter(condicion)


def _filtrar_presentacion_producto(queryset, params):
    presentacion = _entero_positivo(params, "presentacion")
    producto = _entero_positivo(params, "producto")
    if presentacion is not None:
        queryset = queryset.filter(presentacion_id=presentacion)
    if producto is not None:
        queryset = queryset.filter(presentacion__producto_id=producto)
    return queryset


def _filtrar_tipo(queryset, params, permitidos):
    tipo = _texto(params, "tipo")
    if tipo:
        if tipo not in permitidos:
            raise ValidationError({"tipo": ["El tipo de movimiento no es válido."]})
        queryset = queryset.filter(tipo=tipo)
    return queryset


class MovimientoInventarioViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MovimientoInventarioSerializer
    permission_classes = [IsAuthenticated, EsAdministradorOAlmacenista]
    http_method_names = ["get", "head", "options"]

    def get_queryset(self):
        params = self.request.query_params
        queryset = movimientos_con_origen()
        queryset = _filtrar_presentacion_producto(queryset, params)
        queryset = _filtrar_tipo(queryset, params, TIPOS_MOVIMIENTO)
        queryset = _filtrar_fechas(queryset, params)
        return _filtrar_busqueda(
            queryset,
            _texto(params, "buscar"),
            (
                "presentacion__sku",
                "presentacion__codigo_barras",
                "presentacion__producto__nombre",
                "presentacion__producto__categoria__nombre",
                "presentacion__producto__marca__nombre",
                "detalle_compra__compra__numero_factura_proveedor",
                "detalle_venta__venta__numero",
                "ajuste_inventario__motivo",
            ),
        ).order_by("-id")


class AjusteInventarioViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = AjusteInventarioSerializer
    permission_classes = [IsAuthenticated, EsAdministradorOAlmacenista]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        params = self.request.query_params
        queryset = ajustes_con_origen()
        queryset = _filtrar_presentacion_producto(queryset, params)
        queryset = _filtrar_tipo(queryset, params, TIPOS_AJUSTE)
        queryset = _filtrar_fechas(queryset, params)
        return _filtrar_busqueda(
            queryset,
            _texto(params, "buscar"),
            (
                "presentacion__sku",
                "presentacion__codigo_barras",
                "presentacion__producto__nombre",
                "presentacion__producto__categoria__nombre",
                "presentacion__producto__marca__nombre",
                "motivo",
            ),
        ).order_by("-id")

    def perform_create(self, serializer):
        ajuste = serializer.save()
        serializer.instance = self.get_queryset().get(pk=ajuste.pk)
