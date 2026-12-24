"""Plantillas base de bautismo y matrimonio: la nota marginal conserva su letra y baja lo que sigue."""
from django.db import migrations

from apps.sacramentos.domain.plantillas_base import elementos_base


def actualizar_bases(apps, schema_editor):
    Plantilla = apps.get_model('sacramentos', 'PlantillaCertificadoModel')
    for tipo in ('BAUTISMO', 'MATRIMONIO'):
        Plantilla.objects.filter(es_base=True, tipo_sacramento=tipo).update(elementos=elementos_base(tipo))


class Migration(migrations.Migration):

    dependencies = [
        ("sacramentos", "0012_bases_desde_modelos_word"),
    ]

    operations = [migrations.RunPython(actualizar_bases, migrations.RunPython.noop)]
