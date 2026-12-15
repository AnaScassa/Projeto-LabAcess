from django.db.models import F
from django.utils import timezone
from django.http import StreamingHttpResponse
from rest_framework.decorators import api_view, permission_classes, renderer_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..models import Acesso, NotificacaoUsuario
from .permissoes import pegar_payload, verificar_permissoes
from .shared import EventStreamRenderer, redis_client


@api_view(["GET", "DELETE"])
@permission_classes([IsAuthenticated])
def notificacoes_usuario(request):
    usuario_id = pegar_payload(request)
    verificar_permissoes(request)

    if request.method == "DELETE":
        apagadas, _ = NotificacaoUsuario.objects.filter(usuario_id=usuario_id).delete()
        return Response({"apagadas": apagadas})

    notificacoes = (
        NotificacaoUsuario.objects.filter(usuario_id=usuario_id)
        .select_related("acesso__usuario")
        .order_by(F("acesso__data_acesso").desc(nulls_last=True), "-id")
    )
    acesso_ids = [
        notificacao.acesso_id
        for notificacao in notificacoes
        if notificacao.acesso_id
    ]
    mensagens_por_acesso = dict(
        Acesso.objects.filter(id__in=acesso_ids).values_list("id", "desc_evento")
    )

    dados = []
    for notificacao in notificacoes:
        acesso = notificacao.acesso
        data_hora = (
            timezone.localtime(acesso.data_acesso)
            if acesso and acesso.data_acesso
            else None
        )
        dados.append(
            {
                "id": notificacao.id,
                "acesso": {
                    "id": acesso.id,
                    "nome_usuario": acesso.usuario.nome_usuario,
                    "matricula": acesso.usuario.matricula,
                    "esta_ativo": acesso.usuario.esta_ativo,
                    "data": data_hora.date() if data_hora else None,
                    "hora": data_hora.time() if data_hora else None,
                    "porta": acesso.desc_leitor,
                    "mensagem": mensagens_por_acesso.get(
                        notificacao.acesso_id,
                        acesso.desc_evento,
                    ),
                }
                if acesso
                else None,
            }
        )

    return Response(dados)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
@renderer_classes([EventStreamRenderer])
def notificacoes_usuario_stream(request):
    usuario_id = pegar_payload(request)
    verificar_permissoes(request)
    canal = f"notificacoes_usuario:{usuario_id}"

    def eventos():
        pubsub = redis_client.pubsub()
        pubsub.subscribe(canal)
        try:
            for mensagem in pubsub.listen():
                if mensagem["type"] == "message":
                    yield f"data: {mensagem['data']}\n\n"
        finally:
            pubsub.unsubscribe(canal)
            pubsub.close()

    response = StreamingHttpResponse(eventos(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response
