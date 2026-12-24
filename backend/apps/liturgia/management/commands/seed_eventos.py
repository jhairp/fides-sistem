"""
Crea eventos litúrgicos de ejemplo en el mes actual y el siguiente (datos ficticios, sin personas reales).
Pasa por el caso de uso, así que respeta las reglas de choque de horario. No borra nada.
Si ya existen eventos de ejemplo, no hace nada.

    python manage.py seed_eventos [--usuario USERNAME]
"""
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from apps.liturgia.domain.evento import EventoError
from apps.liturgia.factories import get_crear_reserva, get_programar_evento, get_registrar_pago
from apps.liturgia.models import EventoLiturgicoModel, ReservaEventoModel, TipoEventoCapillaModel
from apps.sacramentos.adapters.secondary.sacerdotes import sacerdotes_de_capilla
from apps.sacramentos.models import CapillaModel

MARCA = 'EVENTO DE EJEMPLO'

# (día de la semana 0=lunes, hora, minuto, código de tipo, título, intención, solicitante, duración)
PLANTILLA = [
    (6, 8, 0, 'MISA', 'MISA DOMINICAL', 'POR LA COMUNIDAD PARROQUIAL', 'PARROQUIA', 60),
    (6, 10, 0, 'BAUTISMO', 'BAUTIZOS COMUNITARIOS', 'NIÑOS DE LA CATEQUESIS PREBAUTISMAL', 'CATEQUESIS', 90),
    (6, 19, 0, 'MISA', 'MISA VESPERTINA', 'POR LAS FAMILIAS DE LA PARROQUIA', 'PARROQUIA', 60),
    (0, 19, 0, 'MISA_DIFUNTO', 'MISA DE DIFUNTOS', 'POR EL ETERNO DESCANSO DE LOS FIELES DIFUNTOS', 'FAMILIAS DOLIENTES', 45),
    (2, 18, 30, 'MISA_SALUD', 'MISA DE SANACIÓN', 'POR LA SALUD DE LOS ENFERMOS DE LA COMUNIDAD', 'PASTORAL DE LA SALUD', 60),
    (4, 19, 0, 'ACCION_GRACIAS', 'ACCIÓN DE GRACIAS', 'POR LOS FAVORES RECIBIDOS', 'GRUPO DE ORACIÓN', 45),
    (5, 11, 0, 'MATRIMONIO', 'CELEBRACIÓN MATRIMONIAL', 'POR LOS NUEVOS ESPOSOS', 'PASTORAL FAMILIAR', 90),
    (5, 16, 0, 'PRIMERA_COMUNION', 'PRIMERAS COMUNIONES', 'POR LOS NIÑOS DE PRIMERA COMUNIÓN', 'CATEQUESIS', 90),
]


class Command(BaseCommand):
    help = 'Crea eventos litúrgicos de ejemplo (mes actual y siguiente).'

    def add_arguments(self, parser):
        parser.add_argument('--usuario', help='Usuario que figura como registrador (por defecto, el primer superusuario).')
        parser.add_argument('--maximo', type=int, default=25)

    def handle(self, *args, **opts):
        if EventoLiturgicoModel.objects.filter(observaciones=MARCA).exists():
            self.stdout.write('Ya existen eventos de ejemplo; no se crea nada.')
            return
        User = get_user_model()
        usuario = (User.objects.filter(username=opts['usuario']).first() if opts['usuario']
                   else User.objects.filter(is_superuser=True).order_by('id').first())
        if not usuario:
            raise CommandError('No hay usuario registrador: use --usuario.')
        # Preferir capillas con usuarios asignados, para que los eventos se vean en el calendario
        capillas = list(CapillaModel.objects.filter(estado='ACTIVA')
                        .annotate(n_usuarios=Count('usuarios_asignados')).order_by('-n_usuarios', '-es_sede_principal', 'nombre')[:4])
        if not capillas:
            raise CommandError('No hay capillas activas.')
        sacerdotes = {c.id: [p for p, _ in sacerdotes_de_capilla(c.id) if p.estado == 'ACTIVO'][:4] for c in capillas}

        hoy = timezone.localdate()
        inicio_mes = hoy.replace(day=1)
        dias = [inicio_mes + timedelta(days=i) for i in range(62)]
        # Tipo ofrecido (activo) por cada capilla, por código
        ofertas = {(str(f.capilla_id), f.tipo_evento.codigo): str(f.id) for f in TipoEventoCapillaModel.objects
                   .select_related('tipo_evento').filter(capilla__in=capillas, estado='ACTIVO', tipo_evento__estado='ACTIVO')}
        caso = get_programar_evento()
        ahora = timezone.now()
        creados = 0
        n = 0
        for dia in dias:
            for (dow, h, m, tipo, titulo, intencion, solicitante, dur) in PLANTILLA:
                if dia.weekday() != dow or creados >= opts['maximo']:
                    continue
                capilla = capillas[n % len(capillas)]
                sacerdote = sacerdotes[capilla.id][n % len(sacerdotes[capilla.id])] if sacerdotes[capilla.id] else None
                n += 1
                oferta = ofertas.get((str(capilla.id), tipo))
                if not oferta:
                    self.stdout.write(f'Omitido {titulo} {dia}: {capilla.nombre} no ofrece {tipo}.')
                    continue
                inicio = timezone.make_aware(datetime(dia.year, dia.month, dia.day, h, m))
                datos = {
                    'capilla_id': str(capilla.id), 'tipo_evento_capilla_id': oferta, 'titulo': titulo,
                    'inicio': inicio, 'duracion_minutos': dur,
                    'sacerdote_id': str(sacerdote.id) if sacerdote else None, 'observaciones': MARCA,
                }
                try:
                    with transaction.atomic():
                        eid = caso.ejecutar(datos, usuario, None)
                        # La intención es una reserva pagada en efectivo (datos ficticios)
                        rid = get_crear_reserva().ejecutar({'evento_id': eid, 'solicitante_nombre': solicitante,
                                                            'intencion': intencion, 'origen': 'PRESENCIAL',
                                                            'observaciones': MARCA}, usuario, None, False)
                        total = ReservaEventoModel.objects.get(pk=rid).monto_total
                        if total > 0:
                            get_registrar_pago().ejecutar(rid, {'monto': total, 'metodo': 'EFECTIVO', 'nro_recibo': 'EJEMPLO'},
                                                          usuario, None)
                        if inicio < ahora:
                            EventoLiturgicoModel.objects.filter(pk=eid).update(estado='CELEBRADO')
                    creados += 1
                except EventoError as exc:
                    self.stdout.write(f'Omitido {titulo} {dia}: {exc}')
        self.stdout.write(self.style.SUCCESS(f'{creados} eventos de ejemplo creados.'))
