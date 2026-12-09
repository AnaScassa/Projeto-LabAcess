import json
import os

import pika

from users.models import SafetyTraining, UserProfile


PERMISSIONS_QUEUE = "permissoes_usuario"


class PermissionPublicationError(Exception):
    pass


def open_permission_publisher():
    credentials = pika.PlainCredentials(
        os.getenv("RABBITMQ_USER", "guest"),
        os.getenv("RABBITMQ_PASSWORD", "guest"),
    )
    parameters = pika.ConnectionParameters(
        host=os.getenv("RABBITMQ_HOST", "rabbitmq"),
        port=int(os.getenv("RABBITMQ_PORT", "5672")),
        credentials=credentials,
        socket_timeout=5,
        blocked_connection_timeout=5,
        heartbeat=30,
    )

    connection = pika.BlockingConnection(parameters)
    try:
        channel = connection.channel()
        channel.queue_declare(queue=PERMISSIONS_QUEUE, durable=True)
        channel.confirm_delivery()
    except (pika.exceptions.AMQPError, OSError) as error:
        if connection.is_open:
            connection.close()
        raise PermissionPublicationError(
            f"Não foi possível abrir o canal de permissões no RabbitMQ: {error}"
        ) from error

    return connection, channel


def publish_user_permissions(user, channel=None):
    try:
        training = user.safetytraining
    except SafetyTraining.DoesNotExist:
        training = None

    try:
        profile = user.userprofile
    except UserProfile.DoesNotExist:
        profile = None
    academic_id = (
        "".join(filter(str.isdigit, profile.academic_id))
        if profile and profile.academic_id
        else None
    )
    grupos = list(user.groups.values_list("name", flat=True))

    message = {
        "id_usuario": str(user.pk),
        "is_staff": user.is_staff,
        "is_superuser": user.is_superuser,
        "is_manager": "manager" in grupos,
        "nome": user.first_name[:100] or None,
        "sobrenome": user.last_name[:100] or None,
        "username": user.username,
        "grupos": grupos,
        "academic_id": academic_id,
        "treinado": training.is_trained if training else False,
        "expiracao_treinamento": (
            training.expiration_date.isoformat()
            if training and training.expiration_date
            else None
        ),
    }

    connection = None
    try:
        if channel is None:
            connection, channel = open_permission_publisher()
        channel.basic_publish(
            exchange="",
            routing_key=PERMISSIONS_QUEUE,
            body=json.dumps(message),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,
            ),
            mandatory=True,
        )
    except PermissionPublicationError:
        raise
    except (pika.exceptions.AMQPError, OSError) as error:
        raise PermissionPublicationError(
            f"Não foi possível publicar as permissões no RabbitMQ: {error}"
        ) from error
    finally:
        if connection and connection.is_open:
            connection.close()
