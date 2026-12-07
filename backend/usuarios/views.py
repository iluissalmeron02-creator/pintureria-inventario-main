from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from usuarios.models import Usuario
from usuarios.permissions import EsAdministrador
from usuarios.roles import ROLES
from usuarios.serializers import UsuarioAdministracionSerializer, UsuarioSerializer


class UsuarioViewSet(viewsets.ModelViewSet):
    """Administración de usuarios sin borrado físico."""

    queryset = Usuario.objects.all()
    serializer_class = UsuarioAdministracionSerializer
    http_method_names = ["get", "post", "put", "patch", "head", "options"]
    permission_classes = [IsAuthenticated, EsAdministrador]

    def get_queryset(self):
        queryset = self.queryset.order_by("username", "id")
        buscar = (self.request.query_params.get("buscar") or "").strip()
        if buscar:
            queryset = queryset.filter(
                Q(username__icontains=buscar)
                | Q(first_name__icontains=buscar)
                | Q(last_name__icontains=buscar)
                | Q(email__icontains=buscar)
            )

        activo = (self.request.query_params.get("activo") or "").strip().lower()
        if activo in {"true", "1", "si", "sí"}:
            queryset = queryset.filter(is_active=True)
        elif activo in {"false", "0", "no"}:
            queryset = queryset.filter(is_active=False)

        return queryset

    def perform_create(self, serializer):
        serializer.save(creado_por=self.request.user, actualizado_por=self.request.user)

    def perform_update(self, serializer):
        serializer.save(actualizado_por=self.request.user)

    @action(detail=False, methods=["get"])
    def roles(self, request):
        return Response([{"nombre": rol} for rol in ROLES])


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    """Devuelve los datos del usuario autenticado y sus roles."""
    return Response(UsuarioSerializer(request.user).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    """Invalida el refresh token recibido.

    Es idempotente: un token inválido, expirado o ya revocado también responde
    204 para que el cliente pueda cerrar la sesión local sin bloqueos.
    """
    datos = request.data if isinstance(request.data, dict) else {}
    refresh = datos.get("refresh")

    if isinstance(refresh, str) and refresh.strip():
        try:
            RefreshToken(refresh).blacklist()
        except (TokenError, TypeError, ValueError):
            pass

    return Response(status=204)
