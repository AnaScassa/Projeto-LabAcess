import json
import os

import pika

from users.models import SafetyTraining, UserProfile


PERMISSIONS_QUEUE = "permissoes_usuario"


class PermissionPublicationError(Exception):
    pass


def publish_user_permissions(user):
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
    message = {
        "id_usuario": str(user.pk),
        "is_staff": user.is_staff,
        "is_superuser": user.is_superuser,
        "is_manager": getattr(user, "is_manager", False),
        "nome": user.first_name[:100] or None,
        "sobrenome": user.last_name[:100] or None,
        "username": user.username,
        "academic_id": academic_id,
        "treinado": training.is_trained if training else False,
        "expiracao_treinamento": (
            training.expiration_date.isoformat()
            if training and training.expiration_date
            else None
        ),
    }

    try:
        connection = pika.BlockingConnection(parameters)
        try:
            channel = connection.channel()
            channel.queue_declare(queue=PERMISSIONS_QUEUE, durable=True)
            channel.confirm_delivery()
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
        finally:
            if connection.is_open:
                connection.close()
    except (pika.exceptions.AMQPError, OSError) as error:
        raise PermissionPublicationError(
            f"Não foi possível publicar as permissões no RabbitMQ: {error}"
        ) from error
