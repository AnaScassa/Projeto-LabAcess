from collections import defaultdict
from datetime import date

from django.db.models import Count
from django.http import JsonResponse
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTStatelessUserAuthentication

from ..authentication import TraefikClientCertificateAuthentication
from ..models import Acesso, MrbsEntry, Usuario


def _ultimos_acessos_por_usuario(acessos):
    ultimos_acessos = {}

    for acesso in acessos:
        usuario_id = acesso["usuario_id"]
        if usuario_id not in ultimos_acessos:
            ultimos_acessos[usuario_id] = acesso

    return list(ultimos_acessos.values())


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def lista_acessos(request):
    acessos = Acesso.objects.filter(usuario__esta_ativo=True).values(
        "id",
        "usuario_id",
        "data_acesso",
        "desc_evento",
        "desc_area",
        "desc_leitor",
        "ent_sai",
    )
    return Response(list(acessos), status=status.HTTP_200_OK)


@api_view(["GET"])
@authentication_classes([JWTStatelessUserAuthentication, TraefikClientCertificateAuthentication])
@permission_classes([IsAuthenticated])
def usuarios_ativos(request):
    hoje = date.today()
    acessos = (
        Acesso.objects.filter(data_acesso__date=hoje, usuario__esta_ativo=True)
        .order_by("usuario_id", "-data_acesso")
        .values("id", "usuario_id", "data_acesso", "desc_evento", "desc_area", "ent_sai")
    )
    return JsonResponse(_ultimos_acessos_por_usuario(acessos), safe=False)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acessos_erro(request):
    acessos = Acesso.objects.filter(apontamento__in=[1, 2], usuario__esta_ativo=True).values(
        "id",
        "data_acesso",
        "desc_evento",
        "usuario_id",
        "apontamento",
    )
    return Response(list(acessos), status=status.HTTP_200_OK)


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def mudar_apontamento(request, id):
    try:
        acesso = Acesso.objects.get(id=id, usuario__esta_ativo=True)
        acesso.apontamento = 3
        acesso.save()
        return Response({"msg": "Apontamento desativado com sucesso"})
    except Acesso.DoesNotExist:
        return Response({"erro": "Não encontrado"}, status=404)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def cruzamentos_api(request):
    cruzamentos = (
        Acesso.objects.select_related("usuario")
        .filter(eh_agendado=False, usuario__esta_ativo=True)
        .order_by("-data_acesso")
    )

    return Response(
        [
            {
                "id": cruzamento.id,
                "matricula": cruzamento.usuario.matricula,
                "usuario": cruzamento.usuario.nome_usuario,
                "data_acesso": cruzamento.data_acesso,
            }
            for cruzamento in cruzamentos
        ]
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acessos_agendados(request):
    acessos = (
        Acesso.objects.filter(
            eh_agendado=True,
            ent_sai="1",
            usuario__esta_ativo=True,
        )
        .exclude(usuario__categoriaUsuario="FUNCIONARIO")
        .values("usuario__matricula", "usuario__nome_usuario")
        .annotate(quantidade=Count("id"))
        .order_by("-quantidade")
    )

    return Response(
        [
            {
                "matricula": acesso["usuario__matricula"],
                "usuario": acesso["usuario__nome_usuario"],
                "quantidade": acesso["quantidade"],
            }
            for acesso in acessos
        ]
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def agendamentos_nao_utilizados(request):
    agendamentos = MrbsEntry.objects.using("mariadb").all()

    usuarios = (
        Usuario.objects.filter(esta_ativo=True)
        .exclude(username_mrbs__isnull=True)
        .exclude(username_mrbs="")
        .exclude(categoriaUsuario="FUNCIONARIO")
    )

    usuarios_por_username = {usuario.username_mrbs: usuario for usuario in usuarios}

    acessos = Acesso.objects.select_related("usuario").filter(
        desc_area="CCS_LAB",
        ent_sai="1",
        data_acesso__isnull=False,
        usuario__esta_ativo=True,
    )
    acessos_por_usuario = defaultdict(list)

    for acesso in acessos:
        username = acesso.usuario.username_mrbs
        if username:
            acessos_por_usuario[username].append(acesso.data_acesso.timestamp())

    faltas = defaultdict(int)

    for agendamento in agendamentos:
        username = agendamento.created_by
        if username not in usuarios_por_username:
            continue

        entrou = any(
            agendamento.start_time <= acesso_timestamp <= agendamento.end_time
            for acesso_timestamp in acessos_por_usuario.get(username, [])
        )
        if not entrou:
            faltas[username] += 1

    resultado = []
    for username, quantidade in faltas.items():
        usuario = usuarios_por_username[username]
        resultado.append(
            {
                "matricula": usuario.matricula,
                "usuario": usuario.nome_usuario,
                "quantidade": quantidade,
            }
        )

    resultado.sort(key=lambda item: item["quantidade"], reverse=True)
    return Response(resultado)
