from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("smartcard", "0029_corrigir_schema_notificacaousuario"),
    ]

    operations = [
        migrations.CreateModel(
            name="PermissoesSistema",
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
                ("id_usuario", models.CharField(max_length=20, unique=True)),
                ("is_staff", models.BooleanField(default=False)),
                ("is_superuser", models.BooleanField(default=False)),
                ("is_manager", models.BooleanField(default=False)),
            ],
        ),
    ]
