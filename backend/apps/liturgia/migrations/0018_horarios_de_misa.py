"""
Horarios en que se puede reservar misa en el Santuario y en la sede (decisión de Jhair, 2026-12-25). Se guardan como
franjas de atención: con misas de 1 hora en punto, la franja 10:00-13:00 da las misas de 10, 11 y 12.
Las franjas anteriores de esas dos capillas quedan INACTIVO; no se borra nada. Sin efecto si la capilla no existe.
"""
from datetime import time

from django.db import migrations, models

MANANA, TARDE = (10, 13), (16, 19)
# día (0 = lunes) -> [(desde, hasta, clase)]
SANTUARIO = {
    **{d: [(*MANANA, 'ATENCION'), (*TARDE, 'ATENCION'), (19, 20, 'OCASIONAL')] for d in (0, 2, 4)},
    **{d: [(16, 18, 'ATENCION')] for d in (1, 3)},
    5: [(*MANANA, 'ATENCION')],
    6: [(7, 8, 'ATENCION'), (9, 13, 'ATENCION')],
}
# Sábado y domingo sin definir: esos días no se ofrecen a los feligreses
SEDE = {d: [(*MANANA, 'ATENCION'), (*TARDE, 'ATENCION')] for d in range(5)}


def cargar(apps, schema_editor):
    Capilla = apps.get_model('sacramentos', 'CapillaModel')
    Horario = apps.get_model('liturgia', 'HorarioAtencionModel')
    propias = Capilla.objects.filter(models.Q(legacy_source__isnull=True) | models.Q(legacy_source=''), estado='ACTIVA')
    for capillas, semana in ((propias.filter(nombre__icontains='GRAN PODER'), SANTUARIO),
                             (propias.filter(nombre__icontains='TRINIDAD', es_sede_principal=True), SEDE)):
        for capilla in capillas:
            Horario.objects.filter(capilla=capilla, estado='ACTIVO').update(estado='INACTIVO')
            Horario.objects.bulk_create([
                Horario(capilla=capilla, dia_semana=dia, hora_inicio=time(desde), hora_fin=time(hasta), clase=clase)
                for dia, franjas in semana.items() for desde, hasta, clase in franjas])


class Migration(migrations.Migration):

    dependencies = [
        ('liturgia', '0017_eventos_vistos'),
    ]

    operations = [
        migrations.AlterField(
            model_name='horarioatencionmodel',
            name='clase',
            field=models.CharField(choices=[('ATENCION', 'Atencion'), ('DESCANSO', 'Descanso'), ('OCASIONAL', 'Ocasional')],
                                   default='ATENCION', max_length=20),
        ),
        # Al revertir se conservan los horarios: se editan o dan de baja desde Horarios
        migrations.RunPython(cargar, migrations.RunPython.noop),
    ]
