from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import Usuario
from .utils import validate_password_strength
from core.mixins import CapitalizedFieldsMixin

class UserRegisterSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    """
    DTO para el registro de nuevos usuarios
    """
    capitalized_fields = ('first_name', 'last_name')
    password = serializers.CharField(
        write_only=True,
        required=True,
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
    )

    class Meta:
        model = Usuario
        fields = ['email', 'username', 'first_name', 'last_name', 'password', 'password_confirm', 'role']
        extra_kwargs = {
            'email': {'required': True},
            'username': {'required': True},
            'first_name': {'required': False},
            'last_name': {'required': False},
            'role': {'read_only': True},
        }

    def validate_email(self, value):
        if Usuario.objects.filter(email=value).exists():
            raise serializers.ValidationError("Este email ya está registrado.")
        return value

    def validate_username(self, value):
        if Usuario.objects.filter(username=value).exists():
            raise serializers.ValidationError("Este usuario ya está registrado.")
        return value

    def validate_password(self, value):
        return validate_password_strength(value)

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password": "Las contraseñas no coinciden."})
        return attrs

class UserLoginSerializer(serializers.Serializer):
    """
    DTO para el login de usuarios
    """
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            user = authenticate(request=self.context.get('request'), username=email, password=password)
            if not user:
                raise serializers.ValidationError('Credenciales inválidas.')
            attrs['user'] = user
        else:
            raise serializers.ValidationError('Debe proporcionar email y contraseña.')

        return attrs

class GoogleLoginSerializer(serializers.Serializer):
    """
    DTO para el login con Google: recibe el id_token (credential) devuelto
    por @react-oauth/google en el frontend.
    """
    credential = serializers.CharField(required=True)

class UserResponseSerializer(serializers.ModelSerializer):
    """
    DTO para mostrar información del usuario (sin password)
    """
    class Meta:
        model = Usuario
        fields = ['id', 'email', 'username', 'first_name', 'last_name', 'role', 'is_active', 'email_verified', 'date_joined', 'approved_at', 'last_login']
        read_only_fields = ['id', 'date_joined', 'approved_at', 'last_login']

class PasswordResetRequestSerializer(serializers.Serializer):
    """
    DTO para solicitar reset de contraseña
    """
    email = serializers.EmailField(required=True)

class PasswordResetConfirmSerializer(serializers.Serializer):
    """
    DTO para confirmar reset de contraseña con token
    """
    uid = serializers.CharField(required=True)
    token = serializers.CharField(required=True)
    new_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    new_password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate_new_password(self, value):
        return validate_password_strength(value)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({"new_password": "Las contraseñas no coinciden."})
        return attrs

class PasswordChangeSerializer(serializers.Serializer):
    """
    DTO para cambiar contraseña (usuario autenticado)
    """
    old_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    new_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    new_password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate_new_password(self, value):
        return validate_password_strength(value)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({"new_password": "Las contraseñas no coinciden."})
        return attrs

class EmailVerificationSerializer(serializers.Serializer):
    """
    DTO para verificar código de email
    """
    email = serializers.EmailField(required=True)
    code = serializers.CharField(
        required=True,
        max_length=6,
        min_length=6,
    )
    
    def validate_code(self, value):
        """
        Valida que el código sea numérico
        """
        if not value.isdigit():
            raise serializers.ValidationError("El código debe contener solo números.")
        return value

class ResendVerificationCodeSerializer(serializers.Serializer):
    """
    DTO para reenviar código de verificación
    """
    email = serializers.EmailField(required=True)

class ProfileSerializer(serializers.ModelSerializer):
    """
    DTO de solo lectura con los datos completos de perfil del usuario autenticado
    """
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = [
            'id', 'email', 'username', 'first_name', 'last_name', 'role',
            'date_joined', 'birth_date', 'address', 'phone', 'avatar',
        ]
        read_only_fields = fields

    def get_avatar(self, obj):
        if not obj.avatar:
            return None
        request = self.context.get('request')
        return request.build_absolute_uri(obj.avatar.url) if request else obj.avatar.url

class UserDetailSerializer(ProfileSerializer):
    """
    DTO de solo lectura del detalle de un usuario para el Socio: el perfil más el estado de la cuenta
    (activo, aprobado y último login), para gestionar el rol y el estado desde el detalle en mobile.
    """
    class Meta(ProfileSerializer.Meta):
        fields = ProfileSerializer.Meta.fields + ['is_active', 'approved_at', 'last_login']
        read_only_fields = fields

class ProfileUpdateSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    """
    DTO para editar los datos personales del propio usuario (self-service)
    """
    capitalized_fields = ('first_name', 'last_name')
    address_fields = ('address',)
    class Meta:
        model = Usuario
        fields = ['first_name', 'last_name', 'birth_date', 'address', 'phone']
        extra_kwargs = {
            'first_name': {'required': False},
            'last_name': {'required': False},
            'birth_date': {'required': False},
            'address': {'required': False},
            'phone': {'required': False},
        }

class AvatarUploadSerializer(serializers.ModelSerializer):
    """
    DTO para subir o reemplazar la foto de perfil del usuario autenticado
    """
    avatar = serializers.ImageField(required=True)

    class Meta:
        model = Usuario
        fields = ['avatar']

    def validate_avatar(self, value):
        max_size = 3 * 1024 * 1024
        if value.size > max_size:
            raise serializers.ValidationError('La imagen no puede superar los 3MB.')
        return value

class UpdateUserRoleSerializer(serializers.Serializer):
    """
    DTO para cambiar el rol de un usuario. No admite superuser: esa
    asignación se hace fuera de la API.
    """
    role = serializers.ChoiceField(
        choices=[Usuario.ADMINISTRATOR, Usuario.EMPLOYEE],
        error_messages={
            'invalid_choice': 'Rol inválido. Debe ser "administrator" o "employee".',
            'required': 'Debe indicar el nuevo rol.',
        }
    )

class UpdateUserStatusSerializer(serializers.Serializer):
    """
    DTO para cambiar el estado (activo/inactivo) de un usuario de forma explícita.
    """
    is_active = serializers.BooleanField(
        error_messages={'required': 'Debe indicar el nuevo estado.'}
    )
