from django.db.models import Prefetch, Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from catalogo.models import Presentacion
from compras.models import Compra, DetalleCompra, Proveedor
from compras.serializers import (
    AgregarDetalleCompraSerializer,
    CompraSerializer,
    CrearCompraSerializer,
    ProveedorSerializer,
)
from compras.services import agregar_detalle, confirmar_compra, crear_compra
from usuarios.permissions import EsAdministradorOAlmacenista


class ProveedorViewSet(viewsets.ModelViewSet):
    queryset = Proveedor.objects.all()
    serializer_class = ProveedorSerializer
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_permissions(self):
        return [IsAuthenticated(), EsAdministradorOAlmacenista()]

    def get_queryset(self):
        queryset = self.queryset.order_by("nombre", "id")
        buscar = (self.request.query_params.get("buscar") or "").strip()
        if buscar:
            queryset = queryset.filter(
                Q(nombre__icontains=buscar)
                | Q(rif__icontains=buscar)
                | Q(contacto_nombre__icontains=buscar)
                | Q(telefono__icontains=buscar)
                | Q(email__icontains=buscar)
            )

        activo = (self.request.query_params.get("activo") or "").strip().lower()
        if activo in {"true", "1", "si", "sí"}:
            queryset = queryset.filter(activo=True)
        elif activo in {"false", "0", "no"}:
            queryset = queryset.filter(activo=False)
        return queryset

    def perform_create(self, serializer):
        serializer.save(creado_por=self.request.user, actualizado_por=self.request.user)

    def perform_update(self, serializer):
        serializer.save(actualizado_por=self.request.user)


class CompraViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, EsAdministradorOAlmacenista]

    def get_queryset(self):
        return (
            Compra.objects.select_related("proveedor", "creado_por")
            .prefetch_related(
                Prefetch(
                    "detalles",
                    queryset=DetalleCompra.objects.select_related(
                        "presentacion__producto",
                        "presentacion__formato_presentacion",
                    ).order_by("id"),
                )
            )
            .order_by("-fecha_documento", "-id")
        )

    def list(self, request):
        compras = self.get_queryset()

        confirmada = (request.query_params.get("confirmada") or "").strip().lower()
        if confirmada in {"true", "1", "si", "sí"}:
            compras = compras.filter(confirmada_en__isnull=False)
        elif confirmada in {"false", "0", "no"}:
            compras = compras.filter(confirmada_en__isnull=True)

        buscar = (request.query_params.get("buscar") or "").strip()
        if buscar:
            compras = compras.filter(
                Q(numero_factura_proveedor__icontains=buscar)
                | Q(proveedor__nombre__icontains=buscar)
                | Q(proveedor__rif__icontains=buscar)
            )
        return Response(CompraSerializer(compras, many=True).data)

    def retrieve(self, request, pk=None):
        try:
            compra = self.get_queryset().get(pk=pk)
        except Compra.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(CompraSerializer(compra).data)

    def create(self, request):
        serializador = CrearCompraSerializer(data=request.data)
        serializador.is_valid(raise_exception=True)
        datos = serializador.validated_data

        try:
            proveedor = Proveedor.objects.get(pk=datos["proveedor"])
        except Proveedor.DoesNotExist:
            raise ValidationError({"proveedor": "El proveedor no existe."}) from None

        if not proveedor.activo:
            raise ValidationError({"proveedor": "El proveedor está inactivo."})

        compra = crear_compra(
            proveedor=proveedor,
            numero_factura_proveedor=datos["numero_factura_proveedor"],
            fecha_documento=datos["fecha_documento"],
            usuario=request.user,
        )

        for linea in datos["lineas"]:
            try:
                presentacion = Presentacion.objects.get(pk=linea["presentacion"])
            except Presentacion.DoesNotExist:
                raise ValidationError(
                    {"lineas": f"No existe la presentación {linea['presentacion']}."}
                ) from None
            if not presentacion.activo:
                raise ValidationError({"lineas": "La presentación está inactiva."})
            agregar_detalle(
                compra=compra,
                presentacion=presentacion,
                cantidad=linea["cantidad"],
                costo_unitario=linea["costo_unitario"],
                usuario=request.user,
            )

        compra = self.get_queryset().get(pk=compra.pk)
        return Response(CompraSerializer(compra).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="confirmar")
    def confirmar(self, request, pk=None):
        try:
            compra = self.get_queryset().get(pk=pk)
        except Compra.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        compra = confirmar_compra(compra=compra, usuario=request.user)
        compra = self.get_queryset().get(pk=compra.pk)
        return Response(CompraSerializer(compra).data)

    @action(detail=True, methods=["post"], url_path="detalles")
    def agregar_detalle(self, request, pk=None):
        try:
            compra = Compra.objects.get(pk=pk)
        except Compra.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

        serializador = AgregarDetalleCompraSerializer(data=request.data)
        serializador.is_valid(raise_exception=True)
        datos = serializador.validated_data

        try:
            presentacion = Presentacion.objects.get(pk=datos["presentacion"])
        except Presentacion.DoesNotExist:
            raise ValidationError({"presentacion": "La presentación no existe."}) from None

        if not presentacion.activo:
            raise ValidationError({"presentacion": "La presentación está inactiva."})

        agregar_detalle(
            compra=compra,
            presentacion=presentacion,
            cantidad=datos["cantidad"],
            costo_unitario=datos["costo_unitario"],
            usuario=request.user,
        )
        compra = self.get_queryset().get(pk=compra.pk)
        return Response(CompraSerializer(compra).data)
