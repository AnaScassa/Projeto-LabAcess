import json
import os

import pika


PERMISSIONS_QUEUE = "permissoes_usuario"


class PermissionPublicationError(Exception):
    pass


def publish_user_permissions(user):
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
    }

    try:
        connection = pika.BlockingConnection(parameters)
        try:
            channel = connection.channel()
            channel.queue_declare(queue=PERMISSIONS_QUEUE, durable=True)
            channel.confirm_delivery()
            published = channel.basic_publish(
                exchange="",
                routing_key=PERMISSIONS_QUEUE,
                body=json.dumps(message),
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=2,
                ),
                mandatory=True,
            )
            if not published:
                raise PermissionPublicationError(
                    "RabbitMQ não confirmou a publicação das permissões."
                )
        finally:
            if connection.is_open:
                connection.close()
    except (pika.exceptions.AMQPError, OSError) as error:
        raise PermissionPublicationError(
            "Não foi possível publicar as permissões no RabbitMQ."
        ) from error
