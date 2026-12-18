"""
Catálogo inicial de tipos de evento, su oferta en cada capilla existente y el mapeo de los eventos
ya registrados (campo `tipo` antiguo) a la oferta de su capilla. Reversible: al revertir, el campo
`tipo` se repone desde el código del tipo y el catálogo se borra.
"""
from decimal import Decimal

from django.db import migrations

# (codigo, nombre, categoria, es_comun, duracion, admite_varias_intenciones, precio_base Bs)
CATALOGO = [
    ('MISA', 'MISA', 'MISA', True, 60, False, '0'),
    ('MISA_DIFUNTO', 'MISA DE DIFUNTO', 'MISA', True, 60, True, '120'),
    ('MISA_SALUD', 'MISA DE SALUD', 'MISA', True, 60, True, '350'),
    ('MISA_FIESTA', 'MISA DE FIESTA', 'MISA', True, 60, False, '500'),
    ('ACCION_GRACIAS', 'ACCIÓN DE GRACIAS', 'MISA', True, 60, False, '0'),
    ('BAUTISMO', 'BAUTISMO', 'SACRAMENTO', True, 90, False, '350'),
    ('PRIMERA_COMUNION', 'PRIMERA COMUNIÓN', 'SACRAMENTO', True, 90, False, '0'),
    ('CONFIRMACION', 'CONFIRMACIÓN', 'SACRAMENTO', True, 90, False, '0'),
    ('MATRIMONIO', 'MATRIMONIO', 'SACRAMENTO', True, 90, False, '500'),
    ('OTRO', 'OTRO', 'OTRO', True, 60, False, '0'),
    ('MISA_PRESTES_MAYORES', 'MISA DE PRESTES MAYORES', 'MISA', False, 60, False, '500'),
]
# Específicos y la capilla (por nombre) donde se habilitan
ESPECIFICOS = {'MISA_PRESTES_MAYORES': 'GRAN PODER'}
# Valor antiguo de EventoLiturgicoModel.tipo -> código del catálogo
MAPEO_ANTIGUO = {
    'MISA': 'MISA', 'MISA_DIFUNTOS': 'MISA_DIFUNTO', 'MISA_SALUD': 'MISA_SALUD',
    'ACCION_GRACIAS': 'ACCION_GRACIAS', 'BAUTISMO_COLECTIVO': 'BAUTISMO', 'PRIMERA_COMUNION': 'PRIMERA_COMUNION',
    'CONFIRMACION': 'CONFIRMACION', 'MATRIMONIO': 'MATRIMONIO', 'OTRO': 'OTRO',
}


def crear_catalogo(apps, schema_editor):
    TipoEvento = apps.get_model('liturgia', 'TipoEventoModel')
    TipoEventoCapilla = apps.get_model('liturgia', 'TipoEventoCapillaModel')
    Capilla = apps.get_model('sacramentos', 'CapillaModel')
    Evento = apps.get_model('liturgia', 'EventoLiturgicoModel')

    tipos = {}
    for codigo, nombre, categoria, comun, dur, varias, precio in CATALOGO:
        tipos[codigo], _ = TipoEvento.objects.get_or_create(codigo=codigo, defaults=dict(
            nombre=nombre, categoria=categoria, es_comun=comun, duracion_minutos=dur,
            admite_varias_intenciones=varias, precio_base=Decimal(precio)))

    capillas = list(Capilla.objects.all())
    filas = [TipoEventoCapilla(capilla=c, tipo_evento=t, precio=t.precio_base)
             for t in tipos.values() if t.es_comun for c in capillas]
    for codigo, nombre_capilla in ESPECIFICOS.items():
        t = tipos[codigo]
        filas += [TipoEventoCapilla(capilla=c, tipo_evento=t, precio=t.precio_base)
                  for c in capillas if nombre_capilla in c.nombre.upper()]
    TipoEventoCapilla.objects.bulk_create(filas, ignore_conflicts=True)

    ofertas = {(str(f.capilla_id), f.tipo_evento.codigo): f
               for f in TipoEventoCapilla.objects.select_related('tipo_evento')}
    for e in Evento.objects.filter(tipo_evento_capilla__isnull=True):
        codigo = MAPEO_ANTIGUO.get(e.tipo, 'OTRO')
        oferta = ofertas.get((str(e.capilla_id), codigo))
        if oferta is None:  # capilla sin el tipo: se crea la oferta para no perder el evento
            oferta = TipoEventoCapilla.objects.create(
                capilla_id=e.capilla_id, tipo_evento=tipos[codigo], precio=tipos[codigo].precio_base)
            ofertas[(str(e.capilla_id), codigo)] = oferta
        e.tipo_evento_capilla = oferta
        e.save(update_fields=['tipo_evento_capilla'])


def revertir_catalogo(apps, schema_editor):
    TipoEvento = apps.get_model('liturgia', 'TipoEventoModel')
    TipoEventoCapilla = apps.get_model('liturgia', 'TipoEventoCapillaModel')
    Evento = apps.get_model('liturgia', 'EventoLiturgicoModel')
    inverso = {v: k for k, v in MAPEO_ANTIGUO.items()}
    for e in Evento.objects.select_related('tipo_evento_capilla__tipo_evento').exclude(tipo_evento_capilla=None):
        e.tipo = inverso.get(e.tipo_evento_capilla.tipo_evento.codigo, 'OTRO')
        e.tipo_evento_capilla = None
        e.save(update_fields=['tipo', 'tipo_evento_capilla'])
    TipoEventoCapilla.objects.all().delete()
    TipoEvento.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('liturgia', '0002_tipos_evento'),
    ]

    operations = [
        migrations.RunPython(crear_catalogo, revertir_catalogo),
    ]
