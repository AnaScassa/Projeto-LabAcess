from datetime import date
from .services import vincular_por_matricula
from .models import Emails, Processamento, ConfigPorta, Usuario, Acesso, NotificacaoUsuario, PermissoesSistema
from fuzzywuzzy import fuzz
from dotenv import load_dotenv
from celery import shared_task
from .cruzamento import cruzamento_api

from django.db import DatabaseError, transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.conf import settings
from django.http import StreamingHttpResponse

import logging
import shortuuid
import tempfile
import pandas as pd
import time
import threading
import pika
import json
import base64
import os
import redis
import requests

logger = logging.getLogger(__name__)

load_dotenv()
redis_client=redis.Redis(host="redis",port=6379,db=0,decode_responses=True)


def _registrar_porta_se_nova(desc_area: object) -> None:
    if pd.isna(desc_area):
        return

    porta = str(desc_area).strip()
    if not porta:
        return
    if len(porta) > 20:
        raise ValueError(f"O nome da porta excede o limite de 20 caracteres: {porta!r}")

    ConfigPorta.objects.get_or_create(porta=porta)


def criar_notificacoes_administradores(acesso: Acesso) -> None:
    usuarios_admin = PermissoesSistema.objects.filter(is_superuser=True).values_list("id_usuario", flat=True)
    
    for usuario_id in usuarios_admin:
        notificacao, criada = NotificacaoUsuario.objects.get_or_create(usuario_id=usuario_id, acesso=acesso)
        
        if criada:
            redis_client.publish(f"notificacoes_usuario:{usuario_id}", json.dumps({"tipo": "nova_notificacao", "id": notificacao.id}))

@shared_task(name="smartcard.tasks.verificar_limpeza_processamento")
def verificar_limpeza_processamento(user: str) -> int:
    with transaction.atomic():
        processamentos_usuario = Processamento.objects.select_for_update().filter(Q(user=user) | Q(user__isnull=True))
        tasks_ativas = processamentos_usuario.filter(status__in=["PENDING", "PROCESSANDO"])

        if tasks_ativas.exists():
            return 0

        apagados, _ = processamentos_usuario.filter(status="SUCCESS").delete()

    if apagados:
        redis_client.publish(f"task_completed:{user}", '{"status": "COMPLETED"}')

    return apagados

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "").strip()
N8N_REQUEST_TIMEOUT = (3, 10)
NOTIFICATION_SUBJECT = "Novo uso indevido do cartão detectado"


def enviar_notificacao_n8n(assunto: str, mensagem: str, destinatarios: list[str]) -> None:
    if not N8N_WEBHOOK_URL:
        raise RuntimeError("N8N_WEBHOOK_URL não está configurada.")

    response = requests.post(N8N_WEBHOOK_URL, json={"assunto": assunto, "mensagem": mensagem, "destinatarios": destinatarios}, timeout=N8N_REQUEST_TIMEOUT)
    response.raise_for_status()

def _destinatarios_notificacao(desc_evento: str, usuario: Usuario, matricula: str) -> tuple[list[str], str | None]:
    destinatarios = list(Emails.objects.filter(esta_ativo=True, ativado=True).values_list("email", flat=True))
    if not isinstance(desc_evento, str):
        return destinatarios, None

    #função desativada temporariamente
    #evento_normalizado = " ".join(desc_evento.split()).casefold()
    #if "area não permitida" not in evento_normalizado and "área não permitida" not in evento_normalizado:
    #    return destinatarios, None

    #email_usuario = None
    #if usuario.user_auth is not None:
    #    email_usuario = PermissoesSistema.objects.filter(id_usuario=str(usuario.user_auth)).values_list("username", flat=True).first()

    #if not email_usuario and len(matricula) > 3:
    #    email_usuario = PermissoesSistema.objects.filter(academic_id=matricula[3:]).order_by("id_usuario").values_list("username", flat=True).first()

    #email_usuario = email_usuario.strip() if email_usuario else ""
    #if not email_usuario:
    #    logger.warning("E-mail não encontrado para a matrícula %s no evento de área não permitida.", matricula)
    #    return destinatarios, None

    return destinatarios#, email_usuario


def _mensagem_usuario_area_nao_permitida(nome_usuario: str, matricula: str, data, area: str, leitor: str) -> str:
    return (
        f"Olá, {nome_usuario}.\n\n"
        f"Foi registrado um acesso da matrícula {matricula} em uma área não permitida.\n"
        f"Data e hora: {data}\n"
        f"Área: {area}\n"
        f"Leitor: {leitor}\n\n"
        "Se você acredita que este registro está incorreto, entre em contato "
        "com a equipe responsável pelo laboratório."
    )

FERIADOS_FIXOS = {"01-01", "04-21", "05-01", "09-07", "10-12", "11-02", "11-15", "12-25",}

def eh_fim_de_semana_ou_feriado(data):
    if not data:
        return False

    if isinstance(data, str):
        data = pd.to_datetime(data).date()

    if hasattr(data, "date"):
        data = data.date()

    if data.weekday() >= 5:
        return True

    mes_dia = f"{data.month:02d}-{data.day:02d}"
    return mes_dia in FERIADOS_FIXOS

@shared_task(bind=True, queue="fila_rapida")
def processar_xls(self, caminho_arquivo, task_id):
    df = pd.read_excel(caminho_arquivo)

    for _, row in df.iterrows():
        matricula = str(row.get("MATRICULA", "")).strip()
        desc_evento = row.get("DESC_EVENTO", "")
        apontamento = 0 if desc_evento == "Apontamento Normal" else 1
        eh_aluno = False

        data = timezone.make_aware(pd.to_datetime(row.get("DATA")))
        data_atual = date.today()
        
        if "NOME_ALUNO" in df.columns:
            eh_aluno = True
            hora_dt = pd.to_datetime(str(row["HORA"]).strip(), format="%Y-%m-%d %H:%M:%S")
            ent_sai = str(row.get("ENT_SAI", "")).strip()

            if ent_sai == "1" and (hora_dt.hour >= 18 or hora_dt.hour <= 5):
                desc_evento = "Acesso de aluno após a hora permitida"
                apontamento = 1
                
            if ent_sai == "0" and (hora_dt.hour >= 19 or hora_dt.hour <= 5):
                desc_evento = "Saída de aluno após a hora permitida"
                apontamento = 1
                
            nome_usuario = row.get("NOME_ALUNO", "")
            categoria = matricula[:3]

        elif "NOME_FUNCIONARIO" in df.columns:
            nome_usuario = row.get("NOME_FUNCIONARIO", "")
            categoria = "FUNCIONARIO"
        else:
            nome_usuario = "Desconhecido"
            categoria = "OUTRO"

        usuario, _ = Usuario.objects.get_or_create(matricula=matricula,defaults={"nome_usuario": nome_usuario, "categoriaUsuario": categoria})

        if eh_aluno and apontamento == 0 and eh_fim_de_semana_ou_feriado(data) and ent_sai == "1":
            desc_evento = "Acesso de aluno em dias sem expediente"
            apontamento = 1
        elif eh_aluno and apontamento == 0 and eh_fim_de_semana_ou_feriado(data) and ent_sai == "0":
            desc_evento = "Saída de aluno em dias sem expediente"
            apontamento = 1
                    
        _registrar_porta_se_nova(row.get("DESC_AREA", ""))
        obj, created = Acesso.objects.get_or_create(usuario=usuario, data_acesso=data, desc_evento=desc_evento, desc_area=row.get("DESC_AREA", ""),
            ent_sai=row.get("ENT_SAI", ""), defaults={"desc_leitor": row.get("DESC_LEITOR", ""), "apontamento": apontamento}
        )

        if not created:
            obj.apontamento = apontamento
            obj.save()

        if apontamento == 1 and data.date() == data_atual:
            mensagem = (
                f"Evento: {desc_evento}\n"
                f"Usuario: {nome_usuario}\n"
                f"Matricula: {matricula}\n"
                f"Data/Hora: {data}\n"
                f"Area: {row.get('DESC_AREA', '')}\n"
                f"Leitor: {row.get('DESC_LEITOR', '')}"
            )
            chave = f"uso_indebido:{obj.id}"
            criar_notificacoes_administradores(obj)

            if not redis_client.exists(chave):
                destinatarios, email_usuario = _destinatarios_notificacao(desc_evento, usuario, matricula)
                if destinatarios:
                    enviar_notificacao_n8n(NOTIFICATION_SUBJECT, mensagem, destinatarios)
                if email_usuario:
                    mensagem_usuario = _mensagem_usuario_area_nao_permitida(nome_usuario, matricula, data, str(row.get("DESC_AREA", "")), str(row.get("DESC_LEITOR", "")))
                    enviar_notificacao_n8n("Acesso em área não permitida", mensagem_usuario, [email_usuario])
                redis_client.publish("novos_emails",json.dumps({"assunto": NOTIFICATION_SUBJECT, "mensagem": mensagem}))
                redis_client.set(chave, "1", ex=86400)

        if usuario.user_auth is None:
            tentar_vincular_user_auth.delay(usuario.id)
            print("PROCESSAMENTO FINALIZADO")
        elif usuario.username_mrbs and usuario.categoriaUsuario != "FUNCIONARIO":
            cruzamento_api.delay(usuario.user_auth, usuario.username_mrbs)

    if Acesso.objects.filter(apontamento=0):
        corrigir_entradas_saida_inconsistentes()
        
    Processamento.objects.filter(task_id=task_id).update(status="SUCCESS")
    
@shared_task(bind=True, queue="fila_rapida")
def processar_csv(self, caminho_arquivo, task_id):
    df = pd.read_csv(caminho_arquivo, sep=";", encoding="latin1")
    df.columns = df.columns.str.strip()

    for _, row in df.iterrows():
        matricula = str(row.get("Matrícula", "")).strip()
        desc_evento = row.get("Evento", "")
        apontamento = (0 if desc_evento == "Apontamento Normal" else 1)
        eh_aluno = False
        
        data_str = f"{row.get('Data')} {row.get('Hora')}"
        data = timezone.make_aware(pd.to_datetime(data_str, dayfirst=True))
        data_atual = date.today()
        
        if "Aluno" in df.columns:
            eh_aluno = True
            hora_dt = pd.to_datetime(str(row["Hora"]).strip(), format="%H:%M:%S")
            ent_sai = str(row.get("E/S", "")).strip()

            if ent_sai == "1" and (hora_dt.hour >= 18 or hora_dt.hour <= 5) :
                desc_evento = "Acesso de aluno após a hora permitida"
                apontamento = 1
                
            if ent_sai == "0" and (hora_dt.hour >= 19 or hora_dt.hour <= 5):
                desc_evento = "Saída de aluno após a hora permitida"
                apontamento = 1

            nome_usuario = row.get("Aluno", "")
            categoria = matricula[:3]            

        elif "Prestador" in df.columns:
            nome_usuario = row.get("Prestador", "")
            categoria = "PRESTADOR"

        elif "Funcionário" in df.columns:
            nome_usuario = row.get("Funcionário", "")
            categoria = "FUNCIONARIO"

        else:
            nome_usuario = "Desconhecido"
            categoria = "OUTRO"

        usuario, _ = Usuario.objects.get_or_create(matricula=matricula,defaults={"nome_usuario": nome_usuario, "categoriaUsuario": categoria,})

        if eh_aluno and apontamento == 0 and eh_fim_de_semana_ou_feriado(data):
            desc_evento = "acesso de aluno em dias sem expediente"
            apontamento = 1
        
        _registrar_porta_se_nova(row.get("Área", ""))
        obj, created = Acesso.objects.get_or_create(usuario=usuario, data_acesso=data, desc_evento=desc_evento, desc_area=row.get("Área", ""),
            ent_sai=row.get("E/S", ""), defaults={"desc_leitor": row.get("Leitor", ""), "apontamento": apontamento
        })

        if not created:
            obj.apontamento = apontamento
            obj.save()

        if apontamento == 1 and data.date() == data_atual:
            chave = f"uso_indebido:{obj.id}"
            criar_notificacoes_administradores(obj)

            if not redis_client.exists(chave):
                mensagem = (
                    f"Evento: {desc_evento}\n"
                    f"Usuario: {nome_usuario}\n"
                    f"Matricula: {matricula}\n"
                    f"Data/Hora: {data}\n"
                    f"Area: {row.get('Área', '')}\n"
                    f"Leitor: {row.get('Leitor', '')}"
                )

                destinatarios, email_usuario = _destinatarios_notificacao(desc_evento, usuario, matricula)
                
                if destinatarios:
                    enviar_notificacao_n8n(NOTIFICATION_SUBJECT, mensagem, destinatarios)
                if email_usuario:
                    mensagem_usuario = _mensagem_usuario_area_nao_permitida(nome_usuario, matricula, data, str(row.get("Área", "")), str(row.get("Leitor", "")))
                    enviar_notificacao_n8n("Acesso em área não permitida", mensagem_usuario, [email_usuario])
                    
                redis_client.publish("novos_emails", json.dumps({"assunto": NOTIFICATION_SUBJECT, "mensagem": mensagem}))
                redis_client.set(chave, "1", ex=86400)

        if usuario.user_auth is None:
            tentar_vincular_user_auth.delay(usuario.id)
        elif usuario.username_mrbs and usuario.categoriaUsuario != "FUNCIONARIO":
            cruzamento_api.delay(usuario.user_auth, usuario.username_mrbs)
            
    if Acesso.objects.filter(apontamento=0):
        corrigir_entradas_saida_inconsistentes()

    Processamento.objects.filter(task_id=task_id).update(status="SUCCESS")

@shared_task(bind=True, queue="fila_media")
def tentar_vincular_user_auth(self, usuario_id):
    self.update_state(state="STARTED")
    usuario = Usuario.objects.filter(id=usuario_id, user_auth__isnull=True).first()

    if not usuario:
        return False

    vinculou = vincular_por_matricula(usuario)

    if not vinculou:
        tentar_vincular_por_nome.delay(usuario.id)
        
    return vinculou

@shared_task(bind=True, queue="fila_pesada")
def tentar_vincular_por_nome(self, usuario_id):
    self.update_state(state="STARTED")
    usuario = Usuario.objects.filter(id=usuario_id, user_auth__isnull=True).first()

    if not usuario or not usuario.nome_usuario:
        return False

    nome_usuario = usuario.nome_usuario.lower().strip()
    melhor = None
    score_max = 0

    usuarios_sincronizados = PermissoesSistema.objects.exclude(nome__isnull=True).values("id_usuario", "nome", "sobrenome").order_by("id_usuario")
    for user in usuarios_sincronizados.iterator():
        nome_db = f"{user['nome'] or ''} {user['sobrenome'] or ''}".lower().strip()

        if not nome_db:
            continue

        score = fuzz.token_sort_ratio(nome_usuario, nome_db)

        if score > score_max:
            score_max = score
            melhor = user

    if melhor and score_max >= 70:
        usuario.user_auth = int(melhor["id_usuario"])
        usuario.save(update_fields=["user_auth"])
        return True

    return False

def marcar_apontamento2(acesso):
    if acesso.desc_evento == "Apontamento Normal":
        if acesso.apontamento != 3:
            acesso.apontamento = 2
            acesso.save(update_fields=["apontamento"])


def corrigir_entradas_saida_inconsistentes():
    
    for usuario in Usuario.objects.all():
        
        for area in Acesso.objects.filter(usuario=usuario).values_list('desc_area', flat=True).distinct():
            acessos = Acesso.objects.filter(usuario=usuario, desc_area=area).order_by('data_acesso')
            stack = None
            
            for acesso in acessos:
                
                if acesso.ent_sai == '1':
                    
                    if stack is not None:
                        marcar_apontamento2(acesso)
                        
                    stack = acesso
                    
                else:  
                    
                    if stack is None:  
                        marcar_apontamento2(acesso)
                        
                    else:
                        
                        if not mesmoDia(stack.data_acesso, acesso.data_acesso):
                            marcar_apontamento2(stack)
                        stack = None
                        
            if stack:
                marcar_apontamento2(stack)


def mesmoDia(data1, data2):
    
    if not data1 or not data2:
        return False

    data1_local = timezone.localtime(data1)
    data2_local = timezone.localtime(data2)

    return (data1_local.year == data2_local.year and data1_local.month == data2_local.month and data1_local.day == data2_local.day)

def _persistir_permissoes_usuario(data):
    if not isinstance(data, dict):
        raise ValueError("A mensagem de permissões deve ser um objeto JSON.")

    user_id = data.get("id_usuario")
    if isinstance(user_id, bool) or not isinstance(user_id, (int, str)):
        raise ValueError("A mensagem de permissões precisa conter um id_usuario válido.")

    user_id = str(user_id).strip()
    if not user_id or len(user_id) > 20:
        raise ValueError("O id_usuario deve conter entre 1 e 20 caracteres.")

    permission_fields = ("is_staff", "is_superuser", "is_manager")
    if any(not isinstance(data.get(field), bool) for field in permission_fields):
        raise ValueError("A mensagem deve informar booleanos para todas as permissões.")

    defaults = {
        field: data[field]
        for field in ("is_staff", "is_superuser")
    }

    grupos = data.get("grupos", [])
    if isinstance(grupos, str):
        try:
            grupos = json.loads(grupos)
        except json.JSONDecodeError as error:
            raise ValueError("O campo grupos deve conter uma lista JSON válida.") from error
    if not isinstance(grupos, list) or any(not isinstance(grupo, str) for grupo in grupos):
        raise ValueError("O campo grupos deve ser uma lista de textos.")
    if data["is_manager"] and "manager" not in grupos:
        grupos.append("manager")
    defaults["grupos"] = grupos
    for field in ("nome", "sobrenome"):
        if field in data:
            value = data[field]
            if value is not None and (not isinstance(value, str) or len(value) > 100):
                raise ValueError(f"O campo {field} deve ser um texto de até 100 caracteres.")
            defaults[field] = value

    if "treinado" in data:
        if not isinstance(data["treinado"], bool):
            raise ValueError("O campo treinado deve ser booleano.")
        defaults["treinado"] = data["treinado"]

    if "expiracao_treinamento" in data:
        expiracao = data["expiracao_treinamento"]
        if expiracao is not None:
            if not isinstance(expiracao, str):
                raise ValueError("A expiração do treinamento deve ser uma data ISO.")
            expiracao = parse_datetime(expiracao)
            if expiracao is None:
                raise ValueError("A expiração do treinamento deve ser uma data ISO válida.")
        defaults["expiracao_treinamento"] = expiracao

    for field, max_length in (("username", 150), ("academic_id", 100)):
        if field in data:
            value = data[field]
            if value is not None and (
                not isinstance(value, str) or len(value) > max_length
            ):
                raise ValueError(
                    f"O campo {field} deve ser um texto de até {max_length} caracteres."
                )
            defaults[field] = value

    PermissoesSistema.objects.update_or_create(
        id_usuario=user_id,
        defaults=defaults,
    )
    return user_id


def processar_mensagem_permissoes(ch, method, properties, body):
    try:
        data = json.loads(body)
        user_id = _persistir_permissoes_usuario(data)
    except (json.JSONDecodeError, TypeError, ValueError) as error:
        logger.error("Mensagem de permissões inválida recebida: %s", error)
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        return

    except DatabaseError:
        user_id = data.get("id_usuario") if isinstance(data, dict) else None
        logger.exception("Falha ao persistir permissões do usuário %s.", user_id)
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
        return

    ch.basic_ack(delivery_tag=method.delivery_tag)


def iniciar_consumer_permissoes():
    while True:
        connection = None
        try:
            credentials = pika.PlainCredentials(os.getenv("RABBITMQ_USER", "guest"), os.getenv("RABBITMQ_PASSWORD", "guest"))
            connection = pika.BlockingConnection(pika.ConnectionParameters(
                host=os.getenv("RABBITMQ_HOST", "rabbitmq"), port=int(os.getenv("RABBITMQ_PORT", "5672")),
                credentials=credentials, heartbeat=60, blocked_connection_timeout=30,
            ))
            channel = connection.channel()
            channel.queue_declare(queue="permissoes_usuario", durable=True)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue="permissoes_usuario", on_message_callback=processar_mensagem_permissoes, auto_ack=False)
            logger.info("Consumidor de permissões conectado ao RabbitMQ.")
            channel.start_consuming()
        except (pika.exceptions.AMQPError, OSError) as error:
            logger.error("Consumidor de permissões desconectado: %r; reconectando.", error)
            time.sleep(5)
        finally:
            if connection and connection.is_open:
                connection.close()
    
def iniciar_consumer_csv():
    while True:
        connection = None
        try:
            connection = pika.BlockingConnection(pika.ConnectionParameters(host="rabbitmq", port=5672, 
                credentials=pika.PlainCredentials("guest", "guest"), heartbeat=60, blocked_connection_timeout=30,
            ))
            
            channel = connection.channel()
            channel.queue_declare(queue="csvs", durable=True)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue="csvs", on_message_callback=callback_csv, auto_ack=False)
            print("Consumidor da fila csvs conectado.", flush=True)
            channel.start_consuming()
            
        except pika.exceptions.AMQPError as erro:
            print(f"Consumidor csvs desconectado: {erro!r}; reconectando...", flush=True)
            time.sleep(5)
            
        finally:
            if connection and connection.is_open:
                connection.close()
    
def callback_csv(ch, method, properties, body):
    
    try:
        dados = json.loads(body)
        nome = dados["nome"]
        conteudo = base64.b64decode(dados["conteudo"])
        user = dados["user"]

        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as arquivo_temp:
            arquivo_temp.write(conteudo)
            caminho_arquivo = arquivo_temp.name

        task_id = shortuuid.uuid()
        Processamento.objects.create(task_id=task_id, status="PENDING", user=user)
        processar_csv.apply_async(args=[caminho_arquivo, task_id], task_id=task_id)
        
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

try:
    connection = pika.BlockingConnection(pika.ConnectionParameters(host="rabbitmq", port=5672, credentials=pika.PlainCredentials("guest", "guest"), 
        heartbeat=60, blocked_connection_timeout=30,))
    
    print("Conectado ao RabbitMQ!")

except Exception as e:
    print("Erro ao conectar:", repr(e))
    raise

consumer_csv_thread = threading.Thread(target=iniciar_consumer_csv, daemon=True) 
consumer_permissoes_thread = threading.Thread(target=iniciar_consumer_permissoes, daemon=True)
consumer_csv_thread.start()
consumer_permissoes_thread.start()