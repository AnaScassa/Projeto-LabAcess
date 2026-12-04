from django.urls import include

from rest_framework.routers import DefaultRouter, path
from .views import (CustomTokenObtainPairView, UserViewSet, UserProfileViewSet, usuarios_privilegiados, atualizar_superusuario, conferir_staff, google_oauth_token)
from .api_internal import internal_users_list, internal_profiles_list, internal_all_data
from rest_framework_simplejwt.views import TokenRefreshView

router = DefaultRouter()
router.register(r"user", UserViewSet, basename="user")
router.register(r"user-profile", UserProfileViewSet, basename="user-profile")

urlpatterns = [
    path("", include(router.urls)),
    path("admin-users/", usuarios_privilegiados, name="usuarios_privilegiados"),
    path("admin-users/<int:user_id>/", atualizar_superusuario, name="atualizar_superusuario"),
    path("conferir-staff/", conferir_staff, name="conferir_staff"),
    path("api/token/", CustomTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("oauth/google/token/", google_oauth_token, name="google_oauth_token"),
    path("internal/users/", internal_users_list, name="internal_users"),
    path("internal/profiles/", internal_profiles_list, name="internal_profiles"),
    path("internal/all-data/", internal_all_data, name="internal_all_data"),
]