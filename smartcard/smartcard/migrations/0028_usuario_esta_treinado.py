from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("smartcard", "0027_usuario_esta_ativo"),
    ]

    operations = [
        migrations.AddField(
            model_name="usuario",
            name="esta_treinado",
            field=models.BooleanField(default=False),
        ),
    ]
