from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from ..models import Usuario
from .permissoes import verificar_permissoes


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def lista_usuarios(request):
    usuarios = Usuario.objects.filter(esta_ativo=True).values("id", "nome_usuario")
    return Response(list(usuarios), status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAdminUser])
def desativar_usuario(request, matricula):
    verificar_permissoes(request)
    esta_ativo = request.data.get("esta_ativo", False)
    if not isinstance(esta_ativo, bool):
        return Response(
            {"erro": "O campo esta_ativo deve ser booleano."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        usuario = Usuario.objects.get(matricula=matricula)
        usuario.esta_ativo = esta_ativo
        usuario.save(update_fields=["esta_ativo"])
        acao = "reativado" if esta_ativo else "desativado"
        return Response(
            {
                "msg": f"Usuário {usuario.nome_usuario} {acao} com sucesso.",
                "esta_ativo": usuario.esta_ativo,
            },
            status=status.HTTP_200_OK,
        )
    except Usuario.DoesNotExist:
        return Response({"erro": "Usuário não encontrado"}, status=status.HTTP_404_NOT_FOUND)
