"""
Registra el ingreso contable de las reservas PAGADAS que aún no lo tienen (las pagadas antes de existir la
contabilidad). Usa el mismo caso de uso que el pago: cuenta del tipo de evento (o 1.1.14), fecha del último pago,
origen RESERVA. Idempotente: las que ya tienen su ingreso válido no se tocan.

    python manage.py registrar_ingresos_reservas [--simular]
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.contabilidad.adapters.secondary.repositories import DjangoContabilidadRepository
from apps.contabilidad.application.use_cases import IngresoDeReservaUseCase
from apps.contabilidad.domain.contabilidad import ContabilidadError
from apps.liturgia.models import ReservaEventoModel


class Command(BaseCommand):
    help = 'Crea el ingreso contable de las reservas pagadas que no lo tienen.'

    def add_arguments(self, parser):
        parser.add_argument('--simular', action='store_true', help='Solo cuenta, no guarda nada')

    def handle(self, *args, simular=False, **opts):
        caso = IngresoDeReservaUseCase(DjangoContabilidadRepository())
        pendientes = (ReservaEventoModel.objects.filter(estado='PAGADA', monto_total__gt=0)
                      .exclude(movimientos_contables__estado='VALIDO').values_list('pk', flat=True))
        creados, errores = 0, []
        with transaction.atomic():
            for pk in pendientes:
                try:
                    with transaction.atomic():
                        if caso.registrar(pk):
                            creados += 1
                except ContabilidadError as exc:
                    errores.append(f'{pk}: {exc}')
            if simular:
                transaction.set_rollback(True)
        for e in errores:
            self.stderr.write(e)
        modo = 'SIMULACIÓN: se crearían' if simular else 'Ingresos creados:'
        self.stdout.write(f'{modo} {creados} (reservas con error: {len(errores)})')
