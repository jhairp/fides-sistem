"""
- Ofertas de tipos de evento de las parroquias externas importadas de Access (capillas con legacy_source)
  pasan a INACTIVO: quedan registradas, pero no se ofrecen.
- El tipo OTRO se da de baja (INACTIVO, con todas sus ofertas). No se borra: los eventos que lo usan se conservan.
Reversible: vuelve a ACTIVO lo que esta migración desactivó.
"""
from django.db import migrations


def aplicar(apps, schema_editor):
    TipoEvento = apps.get_model('liturgia', 'TipoEventoModel')
    TipoEventoCapilla = apps.get_model('liturgia', 'TipoEventoCapillaModel')
    TipoEventoCapilla.objects.filter(capilla__legacy_source__isnull=False).update(estado='INACTIVO')
    TipoEvento.objects.filter(codigo='OTRO').update(estado='INACTIVO')
    TipoEventoCapilla.objects.filter(tipo_evento__codigo='OTRO').update(estado='INACTIVO')


def revertir(apps, schema_editor):
    TipoEvento = apps.get_model('liturgia', 'TipoEventoModel')
    TipoEventoCapilla = apps.get_model('liturgia', 'TipoEventoCapillaModel')
    TipoEvento.objects.filter(codigo='OTRO').update(estado='ACTIVO')
    TipoEventoCapilla.objects.filter(tipo_evento__codigo='OTRO', capilla__legacy_source__isnull=True).update(estado='ACTIVO')
    TipoEventoCapilla.objects.filter(capilla__legacy_source__isnull=False).update(estado='ACTIVO')


class Migration(migrations.Migration):

    dependencies = [
        ('liturgia', '0004_evento_tipo_obligatorio'),
    ]

    operations = [
        migrations.RunPython(aplicar, revertir),
    ]
