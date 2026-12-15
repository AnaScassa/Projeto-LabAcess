from django.db.models import F
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..models import LogSistema, PermissoesSistema
from .permissoes import pegar_payload


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def registrar_log_sistema(request):
    usuario_id = pegar_payload(request)
    acao = request.data.get("acao")
    pagina = request.data.get("pagina")

    if not acao or not pagina:
        return Response(
            {"detail": "Campos 'acao' e 'pagina' são obrigatórios."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        usuario = PermissoesSistema.objects.get(id_usuario=str(usuario_id))
    except PermissoesSistema.DoesNotExist:
        return Response(
            {"detail": "Permissões não encontradas para o usuário."},
            status=status.HTTP_404_NOT_FOUND,
        )

    LogSistema.objects.create(usuario_id=usuario, acao=acao, pagina=pagina)
    return Response({"msg": "Log registrado com sucesso."}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def listar_logs_sistema(request):
    usuario_id = pegar_payload(request)

    try:
        usuario = PermissoesSistema.objects.get(id_usuario=str(usuario_id))
    except PermissoesSistema.DoesNotExist:
        return Response(
            {"detail": "Permissões não encontradas para o usuário."},
            status=status.HTTP_404_NOT_FOUND,
        )

    logs = (
        LogSistema.objects.filter(usuario_id=usuario)
        .annotate(id_usuario=F("usuario_id__id_usuario"))
        .values("id", "id_usuario", "acao", "pagina", "data_hora")
        .order_by("-data_hora")
    )
    return Response(list(logs), status=status.HTTP_200_OK)
