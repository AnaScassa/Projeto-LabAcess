from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("smartcard", "0028_usuario_esta_treinado"),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                'ALTER TABLE "smartcard_notificacaousuario" '
                'DROP CONSTRAINT IF EXISTS '
                '"smartcard_notificaca_usuario_id_72425f68_fk_smartcard"'
            ),
        ),
        migrations.RunSQL(
            sql=(
                'ALTER TABLE "smartcard_notificacaousuario" '
                'DROP CONSTRAINT IF EXISTS '
                '"smartcard_notificacaousuario_acesso_id_key"'
            ),
        ),
        migrations.AlterField(
            model_name="notificacaousuario",
            name="usuario_id",
            field=models.CharField(max_length=20),
        ),
    ]
