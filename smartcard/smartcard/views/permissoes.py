from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponseRedirect
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from ..models import PermissoesSistema


def verificar_permissoes(request):
    usuario_id = pegar_payload(request)

    try:
        permissoes = PermissoesSistema.objects.get(id_usuario=str(usuario_id))
    except PermissoesSistema.DoesNotExist:
        raise PermissionDenied("Permissões não encontradas para o usuário.")

    if not permissoes.is_superuser:
        raise PermissionDenied("Apenas superusuários podem acessar esta API.")

    return True


def pegar_payload(request):
    payload_sessao = request.auth
    usuario_id = payload_sessao.get("id") if payload_sessao is not None else None

    if usuario_id is None:
        raise AuthenticationFailed("O token da sessão não contém informações do usuário.")
    return usuario_id


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def verificar_permissoes_api(request):
    usuario_id = pegar_payload(request)

    try:
        permissoes = PermissoesSistema.objects.get(id_usuario=str(usuario_id))
    except PermissoesSistema.DoesNotExist:
        return Response(
            {"detail": "Permissões não encontradas para o usuário."},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response(
        {
            "is_staff": permissoes.is_staff,
            "is_superuser": permissoes.is_superuser,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def log_off(request):
    usuario_id = pegar_payload(request)
    cache.delete(f"usuario_{usuario_id}_logado")

    request._request.session.flush()
    response = HttpResponseRedirect("/frontend/login")
    response.delete_cookie(
        settings.SESSION_COOKIE_NAME,
        path=settings.SESSION_COOKIE_PATH,
        domain=settings.SESSION_COOKIE_DOMAIN,
        samesite=settings.SESSION_COOKIE_SAMESITE,
    )
    response.delete_cookie(
        settings.CSRF_COOKIE_NAME,
        path=settings.CSRF_COOKIE_PATH,
        domain=settings.CSRF_COOKIE_DOMAIN,
        samesite=settings.CSRF_COOKIE_SAMESITE,
    )
    response["Cache-Control"] = "no-store"
    return response
