"""
Mueve la intención y el solicitante de cada evento a una reserva (una por evento con alguno de esos datos).
- Evento cancelado: reserva CANCELADA, sin pagos.
- Evento de ejemplo (seed_eventos, observaciones 'EVENTO DE EJEMPLO'): reserva PAGADA por el precio de su oferta y un
  pago EFECTIVO por el total con nro_recibo 'MIGRACION'.
- Cualquier otro evento: reserva PAGADA con monto 0 (no se inventan pagos de datos reales); observaciones avisan.
Los eventos sin intención ni solicitante quedan sin reservas (celebraciones de la parroquia).
Reversible: devuelve los datos al evento y borra solo lo creado aquí (observaciones con 'MIGRACION').
"""
from django.db import migrations
from django.db.models import Q
from django.utils import timezone

MARCA_SEED = 'EVENTO DE EJEMPLO'
MARCA = 'MIGRACION'


def mover(apps, schema_editor):
    Evento = apps.get_model('liturgia', 'EventoLiturgicoModel')
    Reserva = apps.get_model('liturgia', 'ReservaEventoModel')
    Pago = apps.get_model('liturgia', 'PagoReservaModel')
    for e in Evento.objects.select_related('tipo_evento_capilla').filter(~Q(intencion='') | ~Q(solicitante='')):
        ejemplo = MARCA_SEED in (e.observaciones or '')
        cancelado = e.estado == 'CANCELADO'
        monto = e.tipo_evento_capilla.precio if (ejemplo or cancelado) else 0
        r = Reserva.objects.create(
            evento=e, tipo_evento_capilla=e.tipo_evento_capilla, solicitante_nombre=e.solicitante or 'SIN NOMBRE',
            intencion=e.intencion, cantidad=1, monto_total=monto, origen='PRESENCIAL', registrado_por=e.registrado_por,
            estado='CANCELADA' if cancelado else 'PAGADA',
            observaciones=MARCA if ejemplo or cancelado else f'{MARCA}: MONTO Y PAGO NO REGISTRADOS ANTES DE LAS RESERVAS',
        )
        if ejemplo and not cancelado and monto > 0:
            Pago.objects.create(reserva=r, monto=monto, fecha=timezone.localtime(e.created_at).date(), metodo='EFECTIVO',
                                nro_recibo=MARCA, registrado_por=e.registrado_por)


def devolver(apps, schema_editor):
    Reserva = apps.get_model('liturgia', 'ReservaEventoModel')
    Pago = apps.get_model('liturgia', 'PagoReservaModel')
    migradas = Reserva.objects.filter(observaciones__startswith=MARCA).select_related('evento')
    for r in migradas:
        e = r.evento
        e.intencion = r.intencion
        e.solicitante = '' if r.solicitante_nombre == 'SIN NOMBRE' else r.solicitante_nombre
        e.save(update_fields=['intencion', 'solicitante'])
    Pago.objects.filter(reserva__in=migradas).delete()
    migradas.delete()


class Migration(migrations.Migration):

    dependencies = [
        ('liturgia', '0008_reservas_y_pagos'),
    ]

    operations = [
        migrations.RunPython(mover, devolver),
    ]
