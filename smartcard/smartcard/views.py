import logging

from rest_framework.decorators import api_view, authentication_classes, permission_classes, renderer_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.renderers import BaseRenderer
from rest_framework_api_key.permissions import HasAPIKey
from rest_framework_simplejwt.authentication import JWTAuthentication, JWTStatelessUserAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from django.conf import settings
from django.db.models import Count, F
from django.http import HttpResponseRedirect, JsonResponse, request
from django.core.cache import cache
from django.db import transaction
from django_celery_results.models import TaskResult
from django.http import StreamingHttpResponse
from django.utils import timezone

from .authentication import TraefikClientCertificateAuthentication
from .receber_resposta import REDIS_CANAL_RESPOSTA, REDIS_KEY_HEARTBEAT_RPA
from .tasks import processar_xls, processar_csv
from .services import salvar_arquivo_temporario
from .models import Emails, PermissoesSistema, Usuario, Acesso, Processamento, NotificacaoUsuario, MrbsEntry, LoggerErro, LogSistema
from .dockhand_api import DockhandApiConfigurationError, DockhandApiError, reiniciar_stack_rpa
from .wazuh_api import ( WazuhAgentNotFound, WazuhApiConfigurationError, WazuhApiError, buscar_status_agente_windows)
from smartcard.rabbitmq.publisher import enviar_mensagem

import shortuuid
import redis, json

from datetime import datetime, timedelta, date
from collections import defaultdict

logger = logging.getLogger(__name__)
redis_client = redis.Redis(host="redis", port=6379, db=0, decode_responses=True)

def _ultimos_acessos_por_usuario(acessos):
    ultimos_acessos = {}

    for acesso in acessos:
        usuario_id = acesso['usuario_id']
        if usuario_id not in ultimos_acessos:
            ultimos_acessos[usuario_id] = acesso

    return list(ultimos_acessos.values())

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def lista_acessos(request):
    acessos = Acesso.objects.filter(usuario__esta_ativo=True).values('id', 'usuario_id', 'data_acesso', 'desc_evento', 'desc_area', 'desc_leitor', 'ent_sai')
    return Response(list(acessos), status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def lista_usuarios(request):
    usuarios = Usuario.objects.filter(esta_ativo=True).values('id', 'nome_usuario')
    return Response(list(usuarios), status=status.HTTP_200_OK)

@api_view(['GET'])
@authentication_classes([JWTStatelessUserAuthentication, TraefikClientCertificateAuthentication])
@permission_classes([IsAuthenticated])
def usuarios_ativos(request):
    hoje = date.today()
    acessos = (Acesso.objects.filter(data_acesso__date=hoje, usuario__esta_ativo=True).order_by('usuario_id', '-data_acesso').
        values('id', 'usuario_id', 'data_acesso', 'desc_evento', 'desc_area', 'ent_sai'))
    return JsonResponse(_ultimos_acessos_por_usuario(acessos), safe=False)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def lista_emails(request):
    verificar_permissoes(request)
    emails = Emails.objects.filter(esta_ativo=True).values('id', 'email', 'criado_em', 'ativado')
    return Response(list(emails), status=status.HTTP_200_OK)

@api_view(['PATCH'])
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
    
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cadastrar_email(request):    
    verificar_permissoes(request) 
    email = request.data.get("email")

    if not email:
        return Response({"erro": "Email não fornecido"}, status=400)

    for existing_email in Emails.objects.filter(email=email):
        if existing_email.esta_ativo and existing_email.ativado:
            return Response({"erro": "Email já cadastrado"}, status=400)
        else:
            existing_email.esta_ativo = True
            existing_email.ativado = True
            existing_email.criado_em = datetime.now()
            existing_email.criado_por = str(request.user.id)
            existing_email.save()
            return Response({"msg": "Email reativado com sucesso"}, status=200)

    Emails.objects.create(email=email, ativado=True, esta_ativo=True, criado_em=datetime.now(), criado_por=str(request.user.id))    
    
    return Response({"msg": "Email cadastrado com sucesso"}, status=201)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def acessos_erro(request):
    acessos = Acesso.objects.filter(apontamento__in=[1, 2], usuario__esta_ativo=True).values('id', 'data_acesso', 'desc_evento', 'usuario_id', 'apontamento')
    
    # 0 = acessos sem erro
    # 1 = acessos com desc_evento inconsistente
    # 2 = acessos com ent_sai inconsistente
    # 3 = acessos com apontamento 1 e 2 já vizualizados pelo usuário

    return Response(list(acessos), status=status.HTTP_200_OK)

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def mudar_apontamento(request, id):

    try:
        ap = Acesso.objects.get(id=id, usuario__esta_ativo=True)
        ap.apontamento = 3
        ap.save()
        return Response({"msg": "Apontamento desativado com sucesso"})
    
    except Acesso.DoesNotExist:
        return Response({"erro": "Não encontrado"}, status=404)


@api_view(["POST"])
@permission_classes([IsAuthenticated | HasAPIKey])
def carregar_acesso(request):
    arquivo = request.FILES.get("file")

    if not arquivo:
        return Response({"erro": "Nenhum arquivo enviado."}, status=status.HTTP_400_BAD_REQUEST)

    if not arquivo.name.endswith((".xls", ".csv")):
        return Response({"erro": "Apenas arquivos .xls e .csv são permitidos."}, status=status.HTTP_400_BAD_REQUEST)

    caminho = salvar_arquivo_temporario(arquivo)
    task_uuid = shortuuid.uuid()
    user_id = request.user.id

    with transaction.atomic():
        Processamento.objects.create(task_id=task_uuid, status="PENDING", user=str(user_id))

    if arquivo.name.endswith(".xls"):
        processar_xls.apply_async(args=[caminho, task_uuid], task_id=task_uuid)
    elif arquivo.name.endswith(".csv"):
        processar_csv.apply_async(args=[caminho, task_uuid], task_id=task_uuid)

    return Response({"message": "Arquivo enviado para processamento.", "task_id": task_uuid, "status": "PENDING", "user": user_id}, status=status.HTTP_202_ACCEPTED)
    
def agora_por_fila():
    return {
        "fila_rapida": TaskResult.objects.filter(status="STARTED", task_name__icontains="tentar_vincular_user_auth").count(),
        "fila_media": TaskResult.objects.filter(status="STARTED",task_name__icontains="tentar_vincular_por_nome").count(),
        "fila_pesada": TaskResult.objects.filter(status="STARTED", task_name__icontains="processar_xls").count(),
    }

        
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
        hora_fim =  agora.strftime("%H%M")

    mensagem = {"user_id": request.user.id, "data_inicio": data_inicio, "hora_inicio": hora_inicio, "data_fim": data_fim, "hora_fim": hora_fim}

    enviar_mensagem("buscar", mensagem)
    return Response({"status": "enviado"})

class EventStreamRenderer(BaseRenderer):
    media_type = "text/event-stream"
    format = "event-stream"
    charset = None
    render_style = "binary"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        return data

@api_view(["GET"])
@permission_classes([IsAuthenticated])
@renderer_classes([EventStreamRenderer])
def emails(request):
    verificar_permissoes(request)
    
    def eventos():
        pubsub=redis_client.pubsub()
        pubsub.subscribe("novos_emails")

        for mensagem in pubsub.listen():
            if mensagem["type"]=="message":
                yield f"data: {mensagem['data']}\n\n"

    response=StreamingHttpResponse(eventos(),content_type="text/event-stream")
    response["Cache-Control"]="no-cache"
    response["X-Accel-Buffering"]="no"
    return response

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def registrar_email(request):
    verificar_permissoes(request)

    Emails.objects.get_or_create(email=request.user.email, criado_por=str(request.user.id), defaults={"esta_ativo": True, "ativado": False, "criado_em": datetime.now()})

    return Response({"message": "Email registrado com sucesso"})

def receber_resposta(request):
    authenticator = JWTAuthentication()

    try:
        header = authenticator.get_header(request)

        if header is None:
            return StreamingHttpResponse(json.dumps({"detail": "Authorization header ausente"}), status=401, content_type="application/json")

        raw_token = authenticator.get_raw_token(header)

        if raw_token is None:
            return StreamingHttpResponse(json.dumps({"detail": "Token ausente"}), status=401, content_type="application/json")

    except AuthenticationFailed as e:
        return StreamingHttpResponse(json.dumps({"detail": str(e.detail)}), status=401, content_type="application/json")

    def eventos():
        pubsub = redis_client.pubsub()
        pubsub.subscribe(REDIS_CANAL_RESPOSTA)

        try:

            for mensagem in pubsub.listen():

                if mensagem["type"] != "message":
                    continue

                dados = mensagem["data"]

                yield f"data: {dados}\n\n"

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
    return Response({"online": dados is not None,"ultimo_sinal": dados.get("recebido_em") if dados else None}, status=status.HTTP_200_OK)

@api_view(["GET"])
@permission_classes([IsAdminUser])
def status_windows(request):
    try:
        dados = buscar_status_agente_windows()
    except WazuhAgentNotFound as error:
        return Response({"detail": str(error)}, status=status.HTTP_404_NOT_FOUND)
    except WazuhApiConfigurationError as error:
        logger.error("Wazuh API configuration error: %s", error)
        return Response({"detail": "Wazuh API is not configured."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except WazuhApiError:
        logger.exception("Could not retrieve Windows agent status from Wazuh.")
        return Response({"detail": "Could not retrieve Windows agent status from Wazuh."}, status=status.HTTP_502_BAD_GATEWAY)

    return Response(dados, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def listar_erros_rpa(request):
    if not request.user.is_superuser:
        return Response({"detail": "Apenas superusuários podem consultar os erros do RPA."}, status=status.HTTP_403_FORBIDDEN)

    erros = LoggerErro.objects.values("id", "mensagem", "data")[:100]
    return Response(list(erros), status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def verificar_id(request, id):
    if str(request.user.id) != str(id):
        return Response({"detail": "O ID informado não corresponde ao usuário autenticado."}, status=status.HTTP_403_FORBIDDEN)

    processamentos = Processamento.objects.filter(user=str(request.user.id)).exclude(status="ERRO")

    if not processamentos.exists():
        return Response({"MENSAGEM": "Usuário sem processamento", "id_procurado": id}, status=201)

    dados = []

    for processo in processamentos:
        dados.append({"id": processo.id, "task_id": processo.task_id, "status": processo.status, "task_id_parent": processo.task_id_parent, "task_name": processo.task_name,})

    return Response({"MENSAGEM": "Processamentos encontrados", "user_id": id, "total": len(dados), "processamentos": dados}, status=200)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def cruzamentos_api(request):
    cruzamentos = Acesso.objects.select_related("usuario").filter(eh_agendado=False, usuario__esta_ativo=True).order_by("-data_acesso")

    return Response([
        {"id": c.id, "matricula": c.usuario.matricula, "usuario": c.usuario.nome_usuario, "data_acesso": c.data_acesso}
        
        for c in cruzamentos
    ])
    
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acessos_agendados(request):

    acessos = (Acesso.objects.filter(eh_agendado=True, ent_sai="1", usuario__esta_ativo=True).exclude(usuario__categoriaUsuario="FUNCIONARIO")
        .values("usuario__matricula", "usuario__nome_usuario").annotate( quantidade=Count("id")).order_by("-quantidade")
    )

    return Response([
        {"matricula": acesso["usuario__matricula"],"usuario": acesso["usuario__nome_usuario"],"quantidade": acesso["quantidade"]}
        for acesso in acessos
    ])

@api_view(["GET", "DELETE"])
@permission_classes([IsAuthenticated])
def notificacoes_usuario(request):
    usuario_id = pegar_payload(request)
    verificar_permissoes(request)
    
    if request.method == "DELETE":
        apagadas, _ = NotificacaoUsuario.objects.filter(usuario_id=usuario_id).delete()
        return Response({"apagadas": apagadas})

    notificacoes = (NotificacaoUsuario.objects.filter(usuario_id=usuario_id).select_related("acesso__usuario")
        .order_by(F("acesso__data_acesso").desc(nulls_last=True), "-id"))
    acesso_ids = [notificacao.acesso_id for notificacao in notificacoes if notificacao.acesso_id]
    mensagens_por_acesso = dict(Acesso.objects.filter(id__in=acesso_ids).values_list("id", "desc_evento"))

    dados = []
    for notificacao in notificacoes:
        acesso = notificacao.acesso
        data_hora = (timezone.localtime(acesso.data_acesso) if acesso and acesso.data_acesso else None)
        dados.append({
            "id": notificacao.id,
            "acesso": {
                "id": acesso.id,
                "nome_usuario": acesso.usuario.nome_usuario,
                "matricula": acesso.usuario.matricula,
                "esta_ativo": acesso.usuario.esta_ativo,
                "data": data_hora.date() if data_hora else None,
                "hora": data_hora.time() if data_hora else None,
                "porta": acesso.desc_leitor,
                "mensagem": mensagens_por_acesso.get(notificacao.acesso_id, acesso.desc_evento),
            } if acesso else None,
        })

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
                if mensagem["type"] != "message":
                    continue

                yield f"data: {mensagem['data']}\n\n"
        finally:
            pubsub.unsubscribe(canal)
            pubsub.close()

    response = StreamingHttpResponse(eventos(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def agendamentos_nao_utilizados(request):
    agendamentos = MrbsEntry.objects.using("mariadb").all()

    usuarios = Usuario.objects.filter(esta_ativo=True).exclude(username_mrbs__isnull=True).exclude(username_mrbs="").exclude(categoriaUsuario="FUNCIONARIO")

    usuarios_por_username = {usuario.username_mrbs: usuario for usuario in usuarios}

    acessos = Acesso.objects.select_related("usuario").filter(desc_area="CCS_LAB", ent_sai="1", data_acesso__isnull=False, usuario__esta_ativo=True)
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

        entrou = False

        for acesso_timestamp in acessos_por_usuario.get(username, []):
            if agendamento.start_time <= acesso_timestamp <= agendamento.end_time:
                entrou = True
                break

        if not entrou:
            faltas[username] += 1

    resultado = []

    for username, quantidade in faltas.items():
        usuario = usuarios_por_username[username]
        resultado.append({"matricula": usuario.matricula, "usuario": usuario.nome_usuario, "quantidade": quantidade})

    resultado.sort(key=lambda x: x["quantidade"], reverse=True)

    return Response(resultado)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def registro_emails(request):    
    verificar_permissoes(request)
    emails = Emails.objects.values()
    return Response(list(emails), status=status.HTTP_200_OK)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def erro_processamento(request):
    processamentos = Processamento.objects.filter(status="ERRO").values("id", "status", "user", "task_name", "atualizado_em")
    return Response(list(processamentos), status=status.HTTP_200_OK)

@api_view(["POST"])
@permission_classes([IsAdminUser])
def desativar_usuario(request, matricula):
    verificar_permissoes(request)
    esta_ativo = request.data.get("esta_ativo", False)
    if not isinstance(esta_ativo, bool):
        return Response({"erro": "O campo esta_ativo deve ser booleano."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        usuario = Usuario.objects.get(matricula=matricula)
        usuario.esta_ativo = esta_ativo
        usuario.save(update_fields=["esta_ativo"])
        acao = "reativado" if esta_ativo else "desativado"
        return Response(
            {"msg": f"Usuário {usuario.nome_usuario} {acao} com sucesso.","esta_ativo": usuario.esta_ativo},
            status=status.HTTP_200_OK,
        )
    except Usuario.DoesNotExist:
        return Response({"erro": "Usuário não encontrado"}, status=status.HTTP_404_NOT_FOUND)
    
@api_view(["POST"])
@permission_classes([IsAuthenticated])   
def reiniciar_rpa(request):
    verificar_permissoes(request)

    enviar_mensagem("reiniciar_rpa", {"user_id": request.user.id})

    return Response({"msg": "Solicitação de reinício do RPA enviada com sucesso."}, status=status.HTTP_200_OK)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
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

    return Response({"msg": "Solicitação de reinício do stack RPA enviada ao Dockhand."}, status=status.HTTP_200_OK)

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
        return Response({"detail": "Permissões não encontradas para o usuário."}, status=status.HTTP_404_NOT_FOUND)

    return Response({ "is_staff": permissoes.is_staff, "is_superuser": permissoes.is_superuser}, status=status.HTTP_200_OK)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def log_off(request):
    usuario_id = pegar_payload(request)

    cache_key = f"usuario_{usuario_id}_logado"
    cache.delete(cache_key)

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

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def registrar_log_sistema(request):
    usuario_id = pegar_payload(request)

    acao = request.data.get("acao")
    pagina = request.data.get("pagina")

    if not acao or not pagina:
        return Response({"detail": "Campos 'acao' e 'pagina' são obrigatórios."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        usuario = PermissoesSistema.objects.get(id_usuario=str(usuario_id))
    except PermissoesSistema.DoesNotExist:
        return Response({"detail": "Permissões não encontradas para o usuário."}, status=status.HTTP_404_NOT_FOUND)

    LogSistema.objects.create(usuario_id=usuario, acao=acao, pagina=pagina)

    return Response({"msg": "Log registrado com sucesso."}, status=status.HTTP_201_CREATED)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def listar_logs_sistema(request):
    usuario_id = pegar_payload(request)

    try:
        usuario = PermissoesSistema.objects.get(id_usuario=str(usuario_id))
    except PermissoesSistema.DoesNotExist:
        return Response({"detail": "Permissões não encontradas para o usuário."}, status=status.HTTP_404_NOT_FOUND)

    logs = (
        LogSistema.objects.filter(usuario_id=usuario)
        .annotate(id_usuario=F("usuario_id__id_usuario"))
        .values("id", "id_usuario", "acao", "pagina", "data_hora")
        .order_by("-data_hora")
    )

    return Response(list(logs), status=status.HTTP_200_OK)