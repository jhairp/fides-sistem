"""
Precarga los feriados nacionales de Bolivia 2027 como bloqueos de toda la parroquia (capilla vacía), de 00:00
a 00:00 del día siguiente (hora de La Paz). Son editables y anulables por el administrador.
Móviles 2027 (Pascua = 28/03): Carnaval 08 y 09/02, Viernes Santo 26/03, Corpus Christi 27/05.
Reversible: borra solo estos bloqueos precargados (registrado_por vacío, motivo FERIADO, 2027).
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.db import migrations

FERIADOS_2027 = [
    ('2027-01-01', 'AÑO NUEVO'),
    ('2027-01-22', 'DÍA DEL ESTADO PLURINACIONAL'),
    ('2027-02-08', 'CARNAVAL (LUNES)'),
    ('2027-02-09', 'CARNAVAL (MARTES)'),
    ('2027-03-26', 'VIERNES SANTO'),
    ('2027-05-01', 'DÍA DEL TRABAJO'),
    ('2027-05-27', 'CORPUS CHRISTI'),
    ('2027-06-21', 'AÑO NUEVO ANDINO AMAZÓNICO'),
    ('2027-08-06', 'DÍA DE LA INDEPENDENCIA'),
    ('2027-11-02', 'DÍA DE TODOS LOS DIFUNTOS'),
    ('2027-12-25', 'NAVIDAD'),
]
LA_PAZ = ZoneInfo('America/La_Paz')


def crear(apps, schema_editor):
    Bloqueo = apps.get_model('liturgia', 'BloqueoCalendarioModel')
    for fecha, nombre in FERIADOS_2027:
        inicio = datetime.fromisoformat(fecha).replace(tzinfo=LA_PAZ)
        Bloqueo.objects.get_or_create(capilla=None, inicio=inicio, motivo='FERIADO',
                                      defaults={'fin': inicio + timedelta(days=1), 'descripcion': nombre})


def borrar(apps, schema_editor):
    Bloqueo = apps.get_model('liturgia', 'BloqueoCalendarioModel')
    Bloqueo.objects.filter(capilla=None, motivo='FERIADO', registrado_por=None, inicio__year=2027).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('liturgia', '0006_horarios_y_bloqueos'),
    ]

    operations = [
        migrations.RunPython(crear, borrar),
    ]
