"""
Precios que dictó Jhair (2026-12-25):
- Santísima Trinidad (sede): solo los tipos de SEDE, con su precio en Bs; los demás quedan INACTIVO en esa capilla.
- Santuario Jesús del Gran Poder: la misa de salud pasa a 300 Bs; el resto conserva su precio.
- Todas las capillas: los tipos sin precio quedan INACTIVO.
No se borra nada y las reservas ya hechas conservan su monto. Sin efecto si la capilla no existe.
"""
from django.db import migrations, models

# Tipos nuevos, solo de la sede: código -> (nombre, categoría, duración, varias intenciones, tipo del que toma la cuenta)
NUEVOS = {
    'CONFIRMACION_ADULTO': ('CONFIRMACIÓN PARA ADULTO', 'SACRAMENTO', 90, False, 'CONFIRMACION'),
    'BAUTIZO_CONFIRMACION_ADULTOS': ('BAUTIZO Y CONFIRMACIÓN PARA ADULTOS', 'SACRAMENTO', 90, False, 'BAUTISMO'),
    'MISA_DIFUNTO_INDIVIDUAL': ('MISA DE DIFUNTO INDIVIDUAL', 'MISA', 60, False, 'MISA_DIFUNTO'),
    'MISA_COMUNITARIA': ('MISA COMUNITARIA POR INTENCIÓN', 'MISA', 60, True, None),
}
SEDE = {
    'BAUTISMO': 350, 'CONFIRMACION_ADULTO': 200, 'BAUTIZO_CONFIRMACION_ADULTOS': 350, 'MISA_DIFUNTO_INDIVIDUAL': 120,
    'MISA_COMUNITARIA': 20, 'MISA_PRESTES_MAYORES': 600, 'MISA_SALUD': 350, 'PRIMERA_COMUNION': 50,
}


def aplicar(apps, schema_editor):
    Capilla = apps.get_model('sacramentos', 'CapillaModel')
    Tipo = apps.get_model('liturgia', 'TipoEventoModel')
    Oferta = apps.get_model('liturgia', 'TipoEventoCapillaModel')
    propias = Capilla.objects.filter(models.Q(legacy_source__isnull=True) | models.Q(legacy_source=''))

    for sede in propias.filter(nombre__icontains='TRINIDAD', es_sede_principal=True):
        for codigo, (nombre, categoria, duracion, varias, cuenta_de) in NUEVOS.items():
            cuenta = Tipo.objects.filter(codigo=cuenta_de).values_list('cuenta_contable_id', flat=True).first()
            Tipo.objects.get_or_create(codigo=codigo, defaults=dict(
                nombre=nombre, categoria=categoria, es_comun=False, duracion_minutos=duracion,
                admite_varias_intenciones=varias, precio_base=SEDE[codigo], cuenta_contable_id=cuenta))
        Oferta.objects.filter(capilla=sede).exclude(tipo_evento__codigo__in=SEDE).update(estado='INACTIVO')
        for tipo in Tipo.objects.filter(codigo__in=SEDE):
            Oferta.objects.update_or_create(capilla=sede, tipo_evento=tipo,
                                            defaults={'precio': SEDE[tipo.codigo], 'estado': 'ACTIVO'})

    Oferta.objects.filter(capilla__in=propias.filter(nombre__icontains='GRAN PODER'),
                          tipo_evento__codigo='MISA_SALUD').update(precio=300)
    Oferta.objects.filter(precio=0).update(estado='INACTIVO')


class Migration(migrations.Migration):

    dependencies = [
        ('liturgia', '0018_horarios_de_misa'),
    ]

    operations = [
        # Al revertir se conservan los precios: se editan en Tipos de evento
        migrations.RunPython(aplicar, migrations.RunPython.noop),
    ]
