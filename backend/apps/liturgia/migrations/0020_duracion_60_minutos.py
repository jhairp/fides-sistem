"""
Todos los tipos de evento duran 60 minutos en todas las capillas (decisión de Jhair, 2026-12-26). Las misas ya lo hacían;
los sacramentos duraban 90. Los eventos ya registrados conservan su duración.
"""
from django.db import migrations


def aplicar(apps, schema_editor):
    apps.get_model('liturgia', 'TipoEventoModel').objects.update(duracion_minutos=60)
    # Vacío = la duración del tipo
    apps.get_model('liturgia', 'TipoEventoCapillaModel').objects.update(duracion_minutos=None)


class Migration(migrations.Migration):

    dependencies = [
        ('liturgia', '0019_precios_por_capilla'),
    ]

    operations = [
        # Al revertir se conserva la duración: se edita en Tipos de evento
        migrations.RunPython(aplicar, migrations.RunPython.noop),
    ]
