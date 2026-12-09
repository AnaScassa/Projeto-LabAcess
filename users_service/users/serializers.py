import logging

from django.db import DatabaseError
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import UserProfile, DegreeArea, User
from .rabbitmq import PermissionPublicationError, publish_user_permissions

logger = logging.getLogger(__name__)

class UserProfileSerializer(serializers.ModelSerializer):
    degree_area = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=DegreeArea.objects.all()
    )
    is_complete = serializers.ReadOnlyField()

    class Meta:
        model = UserProfile
        fields = [
            "user",
            "degree_area",
            "academic_id",
            "phone",
            "emergency_contact",
            "emergency_phone",
            "is_complete",
        ]


class UserSerializer(serializers.HyperlinkedModelSerializer):
    userProfile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "url",
            "id",
            "username",
            "email",
            "full_name",
            "first_name",
            "last_name",
            "is_superuser",
            "userProfile",
        ]
        read_only_fields = ["is_superuser"]

    def get_userProfile(self, obj):
        request = self.context.get("request")

        if not hasattr(obj, "userprofile"):
            return None

        return request.build_absolute_uri(
            f"/api/user-profile/{obj.id}/"
        )


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "is_superuser",
            "username",
            "first_name",
            "last_name",
            "email",
            "full_name",
        ]
        read_only_fields = ["id", "full_name"]
        
class UserApiSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "username",
            "email",
            "first_name",
            "last_name",
            "date_joined"
        ]
        
class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["id"] = user.id
        token["email"] = user.email
        token["username"] = user.username
        token["is_superuser"] = user.is_superuser
        token["is_staff"] = user.is_staff
        token["iss"] = "users-service"

        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        if not (self.user.is_staff or self.user.is_superuser):
            raise AuthenticationFailed("Apenas usuários staff ou superusuários podem acessar o sistema.")

        return build_login_response(self.user, data)


def build_login_response(user, data=None):
    if data is None:
        refresh = CustomTokenObtainPairSerializer.get_token(user)
        data = {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }

    data.update({
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "is_superuser": user.is_superuser,
        "is_staff": user.is_staff,
    })

    if not user.esta_enviado:
        try:
            publish_user_permissions(user)
            User.objects.filter(pk=user.pk, esta_enviado=False).update(esta_enviado=True)
            user.esta_enviado = True
        except (PermissionPublicationError, DatabaseError):
            logger.exception(
                "Falha ao sincronizar permissões do usuário %s com o SmartCard.",
                user.id,
            )

    return data