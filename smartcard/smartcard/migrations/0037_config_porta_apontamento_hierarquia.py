from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("smartcard", "0036_config_porta"),
    ]

    operations = [
        migrations.AlterField(
            model_name="configporta",
            name="apontamento",
            field=models.CharField(default="0", max_length=100),
        ),
    ]
