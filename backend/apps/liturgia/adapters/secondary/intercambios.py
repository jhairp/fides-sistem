from django.db.models import F, Q
from django.utils import timezone

from apps.authentication.models import User
from apps.liturgia.models import EventoLiturgicoModel, EventoVistoModel, IntercambioEventoModel
from apps.liturgia.ports.intercambio_ports import IntercambioRepositoryPort
from .repositories import DjangoEventoRepository, ocupan

ROLES_CELEBRANTES = {'SACERDOTE', 'RECTOR', 'PARROCO'}


def intercambios_vigentes():
    """Pedidos pendientes que aún se pueden responder (misma regla que `sigue_vigente`)."""
    return IntercambioEventoModel.objects.filter(
        estado='PENDIENTE', evento__estado='PROGRAMADO', evento__fecha_hora_inicio__gt=timezone.now(),
        evento__sacerdote_id=F('solicitante_id'))


def eventos_nuevos(persona_id):
    """
    Eventos por celebrar que el sacerdote aún no vio. Los que registró él mismo no se avisan; una solicitud sin pago
    todavía no está en el calendario: se avisa cuando se paga.
    """
    return ocupan(EventoLiturgicoModel.objects.filter(
        sacerdote_id=persona_id, estado='PROGRAMADO', fecha_hora_fin__gt=timezone.now(),
    )).exclude(registrado_por__persona_id=persona_id).exclude(
        pk__in=EventoVistoModel.objects.filter(sacerdote_id=persona_id).values('evento_id'))


def marcar_eventos_vistos(persona_id, evento_ids):
    propios = EventoLiturgicoModel.objects.filter(pk__in=evento_ids, sacerdote_id=persona_id)
    EventoVistoModel.objects.bulk_create(
        [EventoVistoModel(evento=e, sacerdote_id=persona_id) for e in propios], ignore_conflicts=True)


class DjangoIntercambioRepository(IntercambioRepositoryPort):
    def evento(self, evento_id):
        e = EventoLiturgicoModel.objects.select_for_update().filter(pk=evento_id).first()
        return e and {'id': str(e.pk), 'sacerdote_id': e.sacerdote_id, 'estado': e.estado, 'inicio': e.fecha_hora_inicio}

    def destinos(self, evento_id):
        e = EventoLiturgicoModel.objects.select_related('capilla').get(pk=evento_id)
        cuentas = User.objects.filter(is_active=True, groups__name__in=ROLES_CELEBRANTES, persona__estado='ACTIVO')
        parroquia = e.capilla.parroquia_id
        if parroquia:
            cuentas = cuentas.filter(Q(persona__parroquias_sacerdote__parroquia=parroquia, persona__parroquias_sacerdote__estado='ACTIVO')
                                     | Q(capillas__parroquia=parroquia))
        personas = {u.persona_id: str(u.persona) for u in cuentas.select_related('persona') if u.persona_id != e.sacerdote_id}
        cruces = DjangoEventoRepository().cruces
        return [{'id': str(pk), 'nombre': nombre,
                 'ocupado': bool(cruces(None, pk, e.fecha_hora_inicio, e.fecha_hora_fin, evento_id))}
                for pk, nombre in sorted(personas.items(), key=lambda p: p[1])]

    @staticmethod
    def _datos(i):
        return i and {'id': str(i.pk), 'evento_id': str(i.evento_id), 'solicitante_id': str(i.solicitante_id),
                      'destino_id': str(i.destino_id), 'estado': i.estado}

    def intercambio(self, intercambio_id):
        return self._datos(IntercambioEventoModel.objects.filter(pk=intercambio_id).first())

    def pendiente(self, evento_id):
        return self._datos(IntercambioEventoModel.objects.filter(evento_id=evento_id, estado='PENDIENTE').first())

    def crear(self, evento_id, solicitante_id, destino_id, mensaje):
        return str(IntercambioEventoModel.objects.create(
            evento_id=evento_id, solicitante_id=solicitante_id, destino_id=destino_id, mensaje=mensaje).pk)

    def cambiar_estado(self, intercambio_id, estado):
        IntercambioEventoModel.objects.filter(pk=intercambio_id).update(estado=estado, updated_at=timezone.now())

    def asignar(self, evento_id, sacerdote_id):
        EventoLiturgicoModel.objects.filter(pk=evento_id).update(sacerdote_id=sacerdote_id, updated_at=timezone.now())
        marcar_eventos_vistos(sacerdote_id, [evento_id])  # acaba de aceptarlo: no hace falta avisarle
