import os

import pika
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django_redis import get_redis_connection

from users.rabbitmq import (
    PermissionPublicationError,
    open_permission_publisher,
    publish_user_permissions,
)


LEGACY_QUEUES = ("usuarios_processados", "usuarios_resposta")
User = get_user_model()


def remover_filas_legadas():
    credentials = pika.PlainCredentials(
        os.getenv("RABBITMQ_USER", "guest"),
        os.getenv("RABBITMQ_PASSWORD", "guest"),
    )
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(
            host=os.getenv("RABBITMQ_HOST", "rabbitmq"),
            port=int(os.getenv("RABBITMQ_PORT", "5672")),
            credentials=credentials,
            socket_timeout=5,
            blocked_connection_timeout=5,
            heartbeat=30,
        )
    )
    try:
        channel = connection.channel()
        for queue in LEGACY_QUEUES:
            channel.queue_delete(queue=queue)
    finally:
        if connection.is_open:
            connection.close()


def remover_cache_legado():
    redis_connection = get_redis_connection("default")
    for pattern in ("*users_global_*", "*users_response_*"):
        for key in redis_connection.scan_iter(match=pattern):
            redis_connection.delete(key)


class Command(BaseCommand):
    help = "Remove filas antigas e sincroniza usuários pendentes com o SmartCard."

    def add_arguments(self, parser):
        parser.add_argument(
            "--all",
            action="store_true",
            help="Reenvia também os usuários já marcados como enviados.",
        )

    def handle(self, *args, **options):
        remover_cache_legado()
        try:
            remover_filas_legadas()
        except (pika.exceptions.AMQPError, OSError) as error:
            raise CommandError(
                "Não foi possível remover as filas antigas do RabbitMQ."
            ) from error

        usuarios_enviados = 0
        usuarios_pendentes = User.objects.select_related(
            "safetytraining",
            "userprofile",
        )
        if not options["all"]:
            usuarios_pendentes = usuarios_pendentes.filter(esta_enviado=False)

        connection = None
        try:
            for user in usuarios_pendentes.iterator():
                try:
                    if connection is None:
                        connection, channel = open_permission_publisher()
                    publish_user_permissions(user, channel=channel)
                except PermissionPublicationError as error:
                    raise CommandError(
                        f"Falha ao sincronizar usuário {user.pk} com o SmartCard: {error}"
                    ) from error

                User.objects.filter(
                    pk=user.pk,
                    esta_enviado=False,
                ).update(esta_enviado=True)
                usuarios_enviados += 1
        finally:
            if connection and connection.is_open:
                connection.close()

        self.stdout.write(
            self.style.SUCCESS(
                f"{usuarios_enviados} usuário(s) sincronizado(s) com o SmartCard."
            )
        )
