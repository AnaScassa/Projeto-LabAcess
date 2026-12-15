import django.db.models.deletion
from django.db import migrations, models


def copiar_identificador_externo(apps, schema_editor):
    LogSistema = apps.get_model("smartcard", "LogSistema")
    db_alias = schema_editor.connection.alias

    logs = (
        LogSistema.objects.using(db_alias)
        .select_related("usuario_id")
        .iterator(chunk_size=500)
    )
    for log in logs:
        log.usuario_id_externo_id = log.usuario_id.id_usuario
        log.save(using=db_alias, update_fields=["usuario_id_externo"])


def restaurar_chave_primaria(apps, schema_editor):
    LogSistema = apps.get_model("smartcard", "LogSistema")
    db_alias = schema_editor.connection.alias

    logs = (
        LogSistema.objects.using(db_alias)
        .select_related("usuario_id_externo")
        .iterator(chunk_size=500)
    )
    for log in logs:
        log.usuario_id_id = log.usuario_id_externo.pk
        log.save(using=db_alias, update_fields=["usuario_id"])


class Migration(migrations.Migration):

    dependencies = [
        ("smartcard", "0034_log_sistema"),
    ]

    operations = [
        migrations.AlterField(
            model_name="logsistema",
            name="usuario_id",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="logs",
                to="smartcard.permissoessistema",
            ),
        ),
        migrations.AddField(
            model_name="logsistema",
            name="usuario_id_externo",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="+",
                to="smartcard.permissoessistema",
                to_field="id_usuario",
            ),
        ),
        migrations.RunPython(
            copiar_identificador_externo,
            restaurar_chave_primaria,
        ),
        migrations.AlterField(
            model_name="logsistema",
            name="usuario_id_externo",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="+",
                to="smartcard.permissoessistema",
                to_field="id_usuario",
            ),
        ),
        migrations.RemoveField(
            model_name="logsistema",
            name="usuario_id",
        ),
        migrations.RenameField(
            model_name="logsistema",
            old_name="usuario_id_externo",
            new_name="usuario_id",
        ),
        migrations.AlterField(
            model_name="logsistema",
            name="usuario_id",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="logs",
                to="smartcard.permissoessistema",
                to_field="id_usuario",
            ),
        ),
    ]
