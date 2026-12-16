from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("smartcard", "0035_log_sistema_usuario_id_to_external_id"),
    ]

    operations = [
        migrations.CreateModel(
            name="ConfigPorta",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("porta", models.CharField(max_length=20, unique=True)),
                ("apontamento", models.IntegerField(default=0)),
            ],
        ),
    ]
