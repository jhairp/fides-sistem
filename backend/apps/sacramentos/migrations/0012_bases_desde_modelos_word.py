"""Plantillas base de bautismo y matrimonio según los modelos de Word del Santuario (diciembre 2026)."""
from django.db import migrations

from apps.sacramentos.domain.plantillas_base import elementos_base


def actualizar_bases(apps, schema_editor):
    Plantilla = apps.get_model('sacramentos', 'PlantillaCertificadoModel')
    for tipo in ('BAUTISMO', 'MATRIMONIO'):
        Plantilla.objects.filter(es_base=True, tipo_sacramento=tipo).update(elementos=elementos_base(tipo))


class Migration(migrations.Migration):

    dependencies = [
        ("sacramentos", "0011_precios_certificado_recibo_auditoria"),
    ]

    operations = [migrations.RunPython(actualizar_bases, migrations.RunPython.noop)]
