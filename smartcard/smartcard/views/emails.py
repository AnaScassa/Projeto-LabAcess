from datetime import datetime

from django.http import StreamingHttpResponse
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, renderer_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..models import Emails
from .permissoes import verificar_permissoes
from .shared import EventStreamRenderer, redis_client


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def lista_emails(request):
    verificar_permissoes(request)
    emails = Emails.objects.filter(esta_ativo=True).values("id", "email", "criado_em", "ativado")
    return Response(list(emails), status=status.HTTP_200_OK)


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def desativar_email(request, id):
    verificar_permissoes(request)

    try:
        email_obj = Emails.objects.get(id=id)
        email_obj.esta_ativo = False
        email_obj.ativado = False
        email_obj.modificado_em = datetime.now()
        email_obj.modificado_por = str(request.user.id)
        email_obj.save()
        return Response({"msg": "Email desativado com sucesso"})
    except Emails.DoesNotExist:
        return Response({"erro": "Email não encontrado"}, status=404)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def cadastrar_email(request):
    verificar_permissoes(request)
    email = request.data.get("email")

    if not email:
        return Response({"erro": "Email não fornecido"}, status=400)

    for existing_email in Emails.objects.filter(email=email):
        if existing_email.esta_ativo and existing_email.ativado:
            return Response({"erro": "Email já cadastrado"}, status=400)

        existing_email.esta_ativo = True
        existing_email.ativado = True
        existing_email.criado_em = datetime.now()
        existing_email.criado_por = str(request.user.id)
        existing_email.save()
        return Response({"msg": "Email reativado com sucesso"}, status=200)

    Emails.objects.create(
        email=email,
        ativado=True,
        esta_ativo=True,
        criado_em=datetime.now(),
        criado_por=str(request.user.id),
    )
    return Response({"msg": "Email cadastrado com sucesso"}, status=201)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
@renderer_classes([EventStreamRenderer])
def emails(request):
    verificar_permissoes(request)

    def eventos():
        pubsub = redis_client.pubsub()
        pubsub.subscribe("novos_emails")
        for mensagem in pubsub.listen():
            if mensagem["type"] == "message":
                yield f"data: {mensagem['data']}\n\n"

    response = StreamingHttpResponse(eventos(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def registrar_email(request):
    verificar_permissoes(request)
    Emails.objects.get_or_create(
        email=request.user.email,
        criado_por=str(request.user.id),
        defaults={
            "esta_ativo": True,
            "ativado": False,
            "criado_em": datetime.now(),
        },
    )
    return Response({"message": "Email registrado com sucesso"})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def registro_emails(request):
    verificar_permissoes(request)
    emails = Emails.objects.values()
    return Response(list(emails), status=status.HTTP_200_OK)
