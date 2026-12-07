from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Prefetch
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from catalogo.models import Presentacion
from usuarios.permissions import EsAdministrador, PuedeVender
from ventas.models import DetalleVenta, MetodoPago, TasaCambio, Venta
from ventas.serializers import (
    AnularVentaSerializer,
    CrearVentaSerializer,
    MetodoPagoSerializer,
    VentaSerializer,
)
from ventas.services import (
    actualizar_configuracion,
    anular_venta,
    configuracion_actual,
    registrar_tasa_cambio,
    registrar_venta,
    sincronizar_tasa_bcv,
    tasa_del_dia,
)


class VentaViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in {"tasas", "sincronizar_bcv"}:
            return [IsAuthenticated(), EsAdministrador()]
        if (
            self.action in {"tasa_dia", "configuracion"}
            and getattr(self.request, "method", "GET") == "POST"
        ):
            return [IsAuthenticated(), EsAdministrador()]
        if self.action in {"create", "metodos_pago", "tasa_dia", "configuracion"}:
            return [IsAuthenticated(), PuedeVender()]
        if self.action == "anular":
            return [IsAuthenticated(), EsAdministrador()]
        return [IsAuthenticated(), PuedeVender()]

    def get_queryset(self):
        return (
            Venta.objects.select_related("metodo_pago", "creado_por")
            .prefetch_related(
                Prefetch(
                    "detalles",
                    queryset=DetalleVenta.objects.select_related(
                        "presentacion__producto",
                        "presentacion__formato_presentacion",
                    ).order_by("id"),
                )
            )
            .order_by("-numero")
        )

    def list(self, request):
        ventas = self.get_queryset()
        anulada = (request.query_params.get("anulada") or "").strip().lower()
        if anulada in {"true", "1", "si", "sí"}:
            ventas = ventas.filter(anulada_en__isnull=False)
        elif anulada in {"false", "0", "no"}:
            ventas = ventas.filter(anulada_en__isnull=True)

        buscar = (request.query_params.get("buscar") or "").strip()
        if buscar:
            ventas = ventas.filter(numero__icontains=buscar)

        return Response(VentaSerializer(ventas, many=True).data)

    def retrieve(self, request, pk=None):
        try:
            venta = self.get_queryset().get(pk=pk)
        except Venta.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(VentaSerializer(venta).data)

    def create(self, request):
        serializador = CrearVentaSerializer(data=request.data)
        serializador.is_valid(raise_exception=True)
        datos = serializador.validated_data

        try:
            metodo_pago = MetodoPago.objects.get(pk=datos["metodo_pago"])
        except MetodoPago.DoesNotExist:
            raise ValidationError(
                {"metodo_pago": "El método de pago no existe."}
            ) from None

        presentaciones = Presentacion.objects.in_bulk(
            [linea["presentacion"] for linea in datos["lineas"]]
        )
        lineas = []
        for linea in datos["lineas"]:
            presentacion = presentaciones.get(linea["presentacion"])
            if presentacion is None:
                raise ValidationError({
                    "lineas": f"No existe la presentación {linea['presentacion']}."
                })
            lineas.append({"presentacion": presentacion, "cantidad": linea["cantidad"]})

        venta = registrar_venta(
            usuario=request.user,
            metodo_pago=metodo_pago,
            lineas=lineas,
            descuento_porcentaje=datos["descuento_porcentaje"],
        )
        venta = self.get_queryset().get(pk=venta.pk)
        return Response(VentaSerializer(venta).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="metodos-pago")
    def metodos_pago(self, request):
        metodos = MetodoPago.objects.order_by("nombre")
        return Response(MetodoPagoSerializer(metodos, many=True).data)

    @action(detail=False, methods=["get", "post"], url_path="tasa-dia")
    def tasa_dia(self, request):
        if request.method == "POST":
            class EntradaTasa(serializers.Serializer):
                fecha = serializers.DateField()
                valor = serializers.DecimalField(max_digits=18, decimal_places=6)

            serializador = EntradaTasa(data=request.data)
            serializador.is_valid(raise_exception=True)
            tasa = registrar_tasa_cambio(
                fecha=serializador.validated_data["fecha"],
                valor=serializador.validated_data["valor"],
                usuario=request.user,
            )
            return Response(
                {"fecha": tasa.fecha, "valor": tasa.valor},
                status=status.HTTP_201_CREATED,
            )

        try:
            tasa = tasa_del_dia()
        except DjangoValidationError:
            return Response(
                {
                    "error": {
                        "codigo": "sin_tasa",
                        "mensaje": "No hay tasa de cambio registrada para hoy.",
                    }
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response({"fecha": tasa.fecha, "valor": tasa.valor})

    @action(detail=False, methods=["get", "post"], url_path="configuracion")
    def configuracion(self, request):
        if request.method == "POST":
            class EntradaConfiguracion(serializers.Serializer):
                descuento_maximo_vendedor = serializers.DecimalField(
                    max_digits=5,
                    decimal_places=2,
                )

            serializador = EntradaConfiguracion(data=request.data)
            serializador.is_valid(raise_exception=True)
            configuracion = actualizar_configuracion(
                descuento_maximo_vendedor=serializador.validated_data[
                    "descuento_maximo_vendedor"
                ],
                usuario=request.user,
            )
            return Response({
                "descuento_maximo_vendedor": configuracion.descuento_maximo_vendedor,
            })

        configuracion = configuracion_actual()
        return Response({
            "descuento_maximo_vendedor": configuracion.descuento_maximo_vendedor,
        })

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        try:
            venta = self.get_queryset().get(pk=pk)
        except Venta.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

        serializador = AnularVentaSerializer(data=request.data)
        serializador.is_valid(raise_exception=True)
        venta = anular_venta(
            venta=venta,
            motivo=serializador.validated_data["motivo"],
            usuario=request.user,
        )
        venta = self.get_queryset().get(pk=venta.pk)
        return Response(VentaSerializer(venta).data)

    @action(detail=False, methods=["get"], url_path="tasas")
    def tasas(self, request):
        tasas = TasaCambio.objects.order_by("-fecha")
        return Response([
            {"fecha": tasa.fecha, "valor": tasa.valor}
            for tasa in tasas
        ])

    @action(detail=False, methods=["post"], url_path="sincronizar-bcv")
    def sincronizar_bcv(self, request):
        tasa = sincronizar_tasa_bcv(usuario=request.user)
        return Response(
            {
                "fecha": tasa.fecha,
                "valor": tasa.valor,
                "fuente": "BCV",
            },
            status=status.HTTP_201_CREATED,
        )
