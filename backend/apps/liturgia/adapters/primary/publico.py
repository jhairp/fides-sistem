"""
Calendario público, de solo lectura y sin iniciar sesión (decisión 2026-12-18: el feligrés ve los horarios sin
registrarse y se registra al reservar). Excepción documentada a la regla de AllowAny (security-and-data.md):
solo capillas completas; nunca intenciones, solicitantes, montos ni títulos escritos por el personal.

GET /api/liturgia/publico/capillas/                         capillas publicadas: contacto, fotos, horas de misa por día
                                                             y tipos de evento con su precio
GET /api/liturgia/publico/capillas/{id}/semana/?desde=&hasta= (máx. 42 días: un mes en
                                                             grilla de 6 semanas) libres, misas fijas, bloqueos y
                                                             celebraciones que ocupan su horario (con su estado de pago)
"""
from datetime import datetime, time, timedelta

from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from apps.liturgia.adapters.secondary.repositories import capillas_publicas, ocupan
from apps.liturgia.domain.publico import horas_de_misa
from apps.liturgia.domain.reservas import estado_pago_evento
from apps.liturgia.factories import get_consultar_disponibilidad
from apps.liturgia.models import EventoLiturgicoModel, HorarioAtencionModel, TipoEventoCapillaModel
from apps.sacramentos.adapters.secondary.fotos import ids_fotos

MAX_DIAS = 42  # vistas de mes (6 semanas), semana y agenda


class PublicoThrottle(AnonRateThrottle):
    rate = '120/min'


def _oferta(o):
    return {'id': str(o.id), 'tipo_codigo': o.tipo_evento.codigo, 'tipo_nombre': o.tipo_evento.nombre, 'precio': str(o.precio),
            'admite_varias_intenciones': o.tipo_evento.admite_varias_intenciones, 'duracion_minutos': o.duracion_efectiva}


class CalendarioPublicoViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]
    throttle_classes = [PublicoThrottle]

    def __init__(self, consultar=get_consultar_disponibilidad, **kwargs):
        super().__init__(**kwargs)
        self.consultar_factory = consultar

    def list(self, request):
        capillas = capillas_publicas()
        ofertas = {}
        for o in (TipoEventoCapillaModel.objects.select_related('tipo_evento')
                  .filter(capilla__in=capillas, estado='ACTIVO', tipo_evento__estado='ACTIVO').order_by('tipo_evento__nombre')):
            ofertas.setdefault(o.capilla_id, []).append(_oferta(o))
        franjas = {}
        for h in HorarioAtencionModel.objects.filter(capilla__in=capillas, estado='ACTIVO'):
            franjas.setdefault(h.capilla_id, []).append((h.dia_semana, h.hora_inicio, h.hora_fin, h.clase))
        return Response([{
            'id': str(c.id), 'nombre': c.nombre, 'direccion': c.direccion or '', 'coordenadas_gps': c.coordenadas_gps or '',
            'telefono': c.telefono or '', 'whatsapp': c.whatsapp or '', 'ofertas': ofertas.get(c.id, []),
            'parroquia_nombre': c.parroquia.nombre if c.parroquia else '', 'fotos': ids_fotos(c),
            'horas_misa': horas_de_misa(franjas.get(c.id, [])),
        } for c in capillas])

    @action(detail=True)
    def semana(self, request, pk=None):
        capilla = next((c for c in capillas_publicas() if str(c.id) == str(pk)), None)
        if not capilla:
            return Response({'detail': 'Capilla no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        p = request.query_params
        desde = parse_date(p.get('desde', '')) or timezone.localdate()
        hasta = parse_date(p.get('hasta', '')) or desde + timedelta(days=6)
        if hasta < desde:
            return Response({'hasta': ['Debe ser igual o posterior a desde.']}, status=status.HTTP_400_BAD_REQUEST)
        hasta = min(hasta, desde + timedelta(days=MAX_DIAS - 1))
        inicio = timezone.make_aware(datetime.combine(desde, time.min))
        fin = timezone.make_aware(datetime.combine(hasta + timedelta(days=1), time.min))
        datos = self.consultar_factory().ejecutar(str(capilla.id), inicio, fin)
        eventos = (ocupan(EventoLiturgicoModel.objects.filter(capilla=capilla, fecha_hora_inicio__lt=fin, fecha_hora_fin__gt=inicio))
                   .exclude(estado='CANCELADO').select_related('tipo_evento_capilla__tipo_evento')
                   .prefetch_related('reservas').order_by('fecha_hora_inicio'))
        return Response({
            'capilla': str(capilla.id), 'capilla_nombre': capilla.nombre, 'desde': desde.isoformat(), 'hasta': hasta.isoformat(),
            'configurado': datos['configurado'], 'libres': datos['libres'], 'descansos': datos['descansos'],
            'misas': [{k: m[k] for k in ('inicio', 'fin', 'tipo_evento_capilla', 'tipo_codigo', 'tipo_nombre', 'precio',
                                         'admite_varias_intenciones')} for m in datos['misas']],
            'bloqueos': [{k: b[k] for k in ('inicio', 'fin', 'motivo')} for b in datos['bloqueos']],
            'eventos': [{
                'id': str(e.id), 'inicio': e.fecha_hora_inicio, 'fin': e.fecha_hora_fin, 'estado': e.estado,
                'tipo_evento_capilla': str(e.tipo_evento_capilla_id), 'tipo_codigo': e.tipo_evento_capilla.tipo_evento.codigo,
                'tipo_nombre': e.tipo_evento_capilla.tipo_evento.nombre,
                'admite_varias_intenciones': e.tipo_evento_capilla.tipo_evento.admite_varias_intenciones,
                'estado_pago': estado_pago_evento([r.estado for r in e.reservas.all()]),
            } for e in eventos],
        })
