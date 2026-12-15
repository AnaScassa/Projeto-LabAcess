import logging

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from ..dockhand_api import DockhandApiConfigurationError, DockhandApiError, reiniciar_stack_rpa
from ..wazuh_api import (
    WazuhAgentNotFound,
    WazuhApiConfigurationError,
    WazuhApiError,
    buscar_status_agente_windows,
)
from .permissoes import verificar_permissoes


logger = logging.getLogger("smartcard.views")


@api_view(["GET"])
@permission_classes([IsAdminUser])
def status_windows(request):
    try:
        dados = buscar_status_agente_windows()
    except WazuhAgentNotFound as error:
        return Response({"detail": str(error)}, status=status.HTTP_404_NOT_FOUND)
    except WazuhApiConfigurationError as error:
        logger.error("Wazuh API configuration error: %s", error)
        return Response(
            {"detail": "Wazuh API is not configured."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except WazuhApiError:
        logger.exception("Could not retrieve Windows agent status from Wazuh.")
        return Response(
            {"detail": "Could not retrieve Windows agent status from Wazuh."},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    return Response(dados, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAdminUser])
def reiniciar_windows(request):
    verificar_permissoes(request)

    try:
        reiniciar_stack_rpa()
    except DockhandApiConfigurationError as error:
        logger.error("Dockhand restart request is not configured: %s", error)
        return Response({"detail": str(error)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except DockhandApiError as error:
        logger.error("Dockhand restart request failed: %s", error)
        return Response({"detail": str(error)}, status=status.HTTP_502_BAD_GATEWAY)

    return Response(
        {"msg": "Solicitação de reinício do stack RPA enviada ao Dockhand."},
        status=status.HTTP_200_OK,
    )
