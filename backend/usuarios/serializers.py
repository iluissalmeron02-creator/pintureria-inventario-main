from django.contrib.auth.models import Group
from rest_framework import serializers

from usuarios.models import Usuario
from usuarios.roles import ROLES


class UsuarioSerializer(serializers.ModelSerializer):
    """Datos del usuario autenticado y sus roles."""

    nombre = serializers.SerializerMethodField()
    roles = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = (
            "id",
            "username",
            "nombre",
            "email",
            "is_active",
            "is_superuser",
            "roles",
        )
        read_only_fields = fields

    def get_nombre(self, usuario: Usuario) -> str:
        return usuario.get_full_name().strip()

    def get_roles(self, usuario: Usuario) -> list[str]:
        return list(usuario.groups.order_by("name").values_list("name", flat=True))


class UsuarioAdministracionSerializer(serializers.ModelSerializer):
    """Creación y edición administrativa de usuarios."""

    nombre = serializers.SerializerMethodField()
    roles = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        write_only=True,
    )
    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=False,
        style={"input_type": "password"},
    )

    class Meta:
        model = Usuario
        fields = (
            "id",
            "username",
            "nombre",
            "first_name",
            "last_name",
            "email",
            "is_active",
            "roles",
            "password",
            "date_joined",
            "actualizado_en",
        )
        read_only_fields = (
            "id",
            "nombre",
            "date_joined",
            "actualizado_en",
        )

    def get_nombre(self, usuario: Usuario) -> str:
        return usuario.get_full_name().strip()

    def to_representation(self, instancia):
        datos = super().to_representation(instancia)
        datos["roles"] = list(
            instancia.groups.order_by("name").values_list("name", flat=True)
        )
        return datos

    def validate_username(self, valor):
        consulta = Usuario.objects.filter(username=valor)
        if self.instance is not None:
            consulta = consulta.exclude(pk=self.instance.pk)
        if consulta.exists():
            raise serializers.ValidationError("Ya existe un usuario con este nombre.")
        return valor

    def validate_email(self, valor):
        if not valor:
            return valor

        consulta = Usuario.objects.filter(email__iexact=valor)
        if self.instance is not None:
            consulta = consulta.exclude(pk=self.instance.pk)
        if consulta.exists():
            raise serializers.ValidationError("Ya existe un usuario con este correo.")
        return valor

    def validate_roles(self, valores):
        desconocidos = [rol for rol in valores if rol not in ROLES]
        if desconocidos:
            raise serializers.ValidationError(
                "Rol no permitido: " + ", ".join(desconocidos)
            )
        if len(valores) > 1:
            raise serializers.ValidationError(
                "Un usuario puede tener un único rol en el MVP."
            )
        return valores

    def validate(self, datos):
        if self.instance is None and not datos.get("password"):
            raise serializers.ValidationError(
                {"password": ["La contraseña es obligatoria al crear el usuario."]}
            )
        return datos

    def create(self, datos):
        password = datos.pop("password")
        roles = datos.pop("roles", [])
        usuario = Usuario.objects.create_user(password=password, **datos)
        self._asignar_roles(usuario, roles)
        return usuario

    def update(self, instancia, datos):
        password = datos.pop("password", None)
        roles = datos.pop("roles", None)

        for campo, valor in datos.items():
            setattr(instancia, campo, valor)
        if password:
            instancia.set_password(password)

        instancia.save()
        if roles is not None:
            self._asignar_roles(instancia, roles)
        return instancia

    @staticmethod
    def _asignar_roles(usuario, roles):
        usuario.groups.clear()
        for nombre in roles:
            grupo, _ = Group.objects.get_or_create(name=nombre)
            usuario.groups.add(grupo)
