import shortuuid

from django.db import transaction
from django_celery_results.models import TaskResult
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_api_key.permissions import HasAPIKey

from ..models import LoggerErro, Processamento
from ..services import salvar_arquivo_temporario
from ..tasks import processar_csv, processar_xls


def agora_por_fila():
    return {
        "fila_rapida": TaskResult.objects.filter(
            status="STARTED",
            task_name__icontains="tentar_vincular_user_auth",
        ).count(),
        "fila_media": TaskResult.objects.filter(
            status="STARTED",
            task_name__icontains="tentar_vincular_por_nome",
        ).count(),
        "fila_pesada": TaskResult.objects.filter(
            status="STARTED",
            task_name__icontains="processar_xls",
        ).count(),
    }


@api_view(["POST"])
@permission_classes([IsAuthenticated | HasAPIKey])
def carregar_acesso(request):
    arquivo = request.FILES.get("file")
    if not arquivo:
        return Response({"erro": "Nenhum arquivo enviado."}, status=status.HTTP_400_BAD_REQUEST)

    if not arquivo.name.endswith((".xls", ".csv")):
        return Response(
            {"erro": "Apenas arquivos .xls e .csv são permitidos."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    caminho = salvar_arquivo_temporario(arquivo)
    task_uuid = shortuuid.uuid()
    user_id = request.user.id

    with transaction.atomic():
        Processamento.objects.create(task_id=task_uuid, status="PENDING", user=str(user_id))

    if arquivo.name.endswith(".xls"):
        processar_xls.apply_async(args=[caminho, task_uuid], task_id=task_uuid)
    elif arquivo.name.endswith(".csv"):
        processar_csv.apply_async(args=[caminho, task_uuid], task_id=task_uuid)

    return Response(
        {
            "message": "Arquivo enviado para processamento.",
            "task_id": task_uuid,
            "status": "PENDING",
            "user": user_id,
        },
        status=status.HTTP_202_ACCEPTED,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def verificar_id(request, id):
    if str(request.user.id) != str(id):
        return Response(
            {"detail": "O ID informado não corresponde ao usuário autenticado."},
            status=status.HTTP_403_FORBIDDEN,
        )

    processamentos = Processamento.objects.filter(user=str(request.user.id)).exclude(status="ERRO")
    if not processamentos.exists():
        return Response({"MENSAGEM": "Usuário sem processamento", "id_procurado": id}, status=201)

    dados = [
        {
            "id": processo.id,
            "task_id": processo.task_id,
            "status": processo.status,
            "task_id_parent": processo.task_id_parent,
            "task_name": processo.task_name,
        }
        for processo in processamentos
    ]
    return Response(
        {
            "MENSAGEM": "Processamentos encontrados",
            "user_id": id,
            "total": len(dados),
            "processamentos": dados,
        },
        status=200,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def erro_processamento(request):
    processamentos = Processamento.objects.filter(status="ERRO").values(
        "id",
        "status",
        "user",
        "task_name",
        "atualizado_em",
    )
    return Response(list(processamentos), status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def listar_erros_rpa(request):
    if not request.user.is_superuser:
        return Response(
            {"detail": "Apenas superusuários podem consultar os erros do RPA."},
            status=status.HTTP_403_FORBIDDEN,
        )

    erros = LoggerErro.objects.values("id", "mensagem", "data")[:100]
    return Response(list(erros), status=status.HTTP_200_OK)
