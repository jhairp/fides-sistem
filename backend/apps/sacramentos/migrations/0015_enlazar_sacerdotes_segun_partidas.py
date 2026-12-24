"""Enlaza a los sacerdotes ya registrados con la parroquia de sus partidas (decisión 2026-12-24)."""
from django.db import migrations

from apps.sacramentos.adapters.secondary.sacerdotes import enlazar_segun_partidas


def enlazar(apps, schema_editor):
    enlazar_segun_partidas(apps.get_model('sacramentos', 'PartidaBaseModel'),
                           apps.get_model('sacramentos', 'SacerdoteParroquiaModel'))


class Migration(migrations.Migration):

    dependencies = [
        ("sacramentos", "0014_sacerdotes_parroquia"),
    ]

    operations = [migrations.RunPython(enlazar, migrations.RunPython.noop)]
