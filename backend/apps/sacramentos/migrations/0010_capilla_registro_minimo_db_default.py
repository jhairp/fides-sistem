"""Valor por defecto también en la base: inserciones sin el campo (scripts, migraciones antiguas) no fallan."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("sacramentos", "0009_plantillas_lienzo_por_sacramento"),
    ]

    operations = [
        migrations.AlterField(
            model_name="capillamodel",
            name="registro_minimo",
            field=models.BooleanField(db_default=False, default=False,
                                      help_text="Creada solo con el nombre desde una partida; faltan sus demás datos"),
        ),
    ]
