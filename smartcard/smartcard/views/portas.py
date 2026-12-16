from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..models import ConfigPorta
from .permissoes import verificar_permissoes


def validar_codigo_hierarquia(codigo):
    codigo = str(codigo).strip()
    if codigo == "0":
        return codigo

    segmentos = codigo.split(".")
    if any(not segmento.isdigit() or int(segmento) == 0 for segmento in segmentos):
        raise ValueError(
            "Informe um código hierárquico válido, como 1, 1.1 ou 1.2."
        )

    return codigo


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def listar_configuracao_portas(request):
    verificar_permissoes(request)

    portas = ConfigPorta.objects.order_by("porta").values("porta", "apontamento")
    return Response(list(portas), status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def alterar_apontamento_porta(request, porta):
    verificar_permissoes(request)

    novo_apontamento = request.data.get("apontamento")
    if novo_apontamento is None:
        return Response(
            {"detail": "Informe o novo apontamento da porta."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        codigo = validar_codigo_hierarquia(novo_apontamento)
    except ValueError as error:
        return Response(
            {"detail": str(error)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if codigo != "0" and ConfigPorta.objects.filter(
        apontamento=codigo
    ).exclude(porta=porta).exists():
        return Response(
            {"detail": f"O código {codigo} já está sendo usado por outra porta."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    configuracao, criada = ConfigPorta.objects.get_or_create(porta=porta)
    configuracao.apontamento = codigo
    configuracao.save(update_fields=["apontamento"])

    return Response(
        {
            "porta": configuracao.porta,
            "apontamento": configuracao.apontamento,
            "message": f"Apontamento da porta {porta} alterado com sucesso.",
        },
        status=status.HTTP_200_OK,
    )