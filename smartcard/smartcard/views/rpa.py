import json
from datetime import datetime, timedelta

from django.http import StreamingHttpResponse
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from ..rabbitmq.publisher import enviar_mensagem
from ..receber_resposta import REDIS_CANAL_RESPOSTA, REDIS_KEY_HEARTBEAT_RPA
from .permissoes import verificar_permissoes
from .shared import redis_client


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def buscar_registro(request):
    data_inicio = request.data.get("data_inicio")
    hora_inicio = request.data.get("hora_inicio")
    data_fim = request.data.get("data_fim")
    hora_fim = request.data.get("hora_fim")

    agora = datetime.now()
    hora_calculada = agora - timedelta(minutes=10)

    if data_inicio:
        data_inicio = datetime.strptime(data_inicio, "%Y-%m-%d").strftime("%d%m%Y")
    else:
        data_inicio = agora.strftime("%d%m%Y")

    if hora_inicio:
        hora_inicio = hora_inicio.replace(":", "")
    else:
        hora_inicio = hora_calculada.strftime("%H%M")

    if data_fim:
        data_fim = datetime.strptime(data_fim, "%Y-%m-%d").strftime("%d%m%Y")
    else:
        data_fim = hora_calculada.strftime("%d%m%Y")

    if hora_fim:
        hora_fim = hora_fim.replace(":", "")
    else:
        hora_fim = agora.strftime("%H%M")

    mensagem = {
        "user_id": request.user.id,
        "data_inicio": data_inicio,
        "hora_inicio": hora_inicio,
        "data_fim": data_fim,
        "hora_fim": hora_fim,
    }
    enviar_mensagem("buscar", mensagem)
    return Response({"status": "enviado"})


def receber_resposta(request):
    authenticator = JWTAuthentication()

    try:
        header = authenticator.get_header(request)
        if header is None:
            return StreamingHttpResponse(
                json.dumps({"detail": "Authorization header ausente"}),
                status=401,
                content_type="application/json",
            )

        raw_token = authenticator.get_raw_token(header)
        if raw_token is None:
            return StreamingHttpResponse(
                json.dumps({"detail": "Token ausente"}),
                status=401,
                content_type="application/json",
            )
    except AuthenticationFailed as error:
        return StreamingHttpResponse(
            json.dumps({"detail": str(error.detail)}),
            status=401,
            content_type="application/json",
        )

    def eventos():
        pubsub = redis_client.pubsub()
        pubsub.subscribe(REDIS_CANAL_RESPOSTA)
        try:
            for mensagem in pubsub.listen():
                if mensagem["type"] == "message":
                    yield f"data: {mensagem['data']}\n\n"
        finally:
            pubsub.unsubscribe(REDIS_CANAL_RESPOSTA)
            pubsub.close()

    response = StreamingHttpResponse(eventos(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def ultima_resposta(request):
    ultimo = redis_client.get("ultima_resposta_rpa")
    if not ultimo:
        return Response({"status": None, "quantidade": 0, "criado_em": None})

    try:
        return Response(json.loads(ultimo))
    except (TypeError, ValueError):
        return Response({"status": None, "quantidade": 0, "criado_em": None})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def status_rpa(request):
    heartbeat = redis_client.get(REDIS_KEY_HEARTBEAT_RPA)
    dados = json.loads(heartbeat) if heartbeat else None
    return Response(
        {
            "online": dados is not None,
            "ultimo_sinal": dados.get("recebido_em") if dados else None,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def reiniciar_rpa(request):
    verificar_permissoes(request)
    enviar_mensagem("reiniciar_rpa", {"user_id": request.user.id})
    return Response(
        {"msg": "Solicitação de reinício do RPA enviada com sucesso."},
        status=status.HTTP_200_OK,
    )
