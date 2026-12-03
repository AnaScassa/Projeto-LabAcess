from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("smartcard", "0031_permissoessistema_expiracao_treinamento_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="permissoessistema",
            name="academic_id",
            field=models.CharField(
                blank=True,
                db_index=True,
                max_length=100,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="permissoessistema",
            name="username",
            field=models.CharField(blank=True, max_length=150, null=True),
        ),
    ]
