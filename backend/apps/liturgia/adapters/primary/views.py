from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.permissions import ROLES_GOBIERNO, RolRequeridoPermission, capillas_en_jurisdiccion
from apps.liturgia.domain.evento import EventoError, EventoNoEncontradoError, SinJurisdiccionEventoError
from apps.liturgia.factories import get_cancelar_evento, get_editar_evento, get_programar_evento
from apps.liturgia.models import EventoLiturgicoModel
from .serializers import CancelarEventoSerializer, EventoEscrituraSerializer, EventoPublicoSerializer, EventoSerializer

ROLES_ESCRITURA = ROLES_GOBIERNO | {'SACERDOTE', 'SECRETARIO'}
MAX_DIAS_RANGO = 100


def _es_feligres(user):
    return not user.is_superuser and not user.groups.exclude(name='FELIGRES').exists()


def _error_http(exc):
    if isinstance(exc, SinJurisdiccionEventoError):
        code = status.HTTP_403_FORBIDDEN
    elif isinstance(exc, EventoNoEncontradoError):
        code = status.HTTP_404_NOT_FOUND
    else:
        code = status.HTTP_400_BAD_REQUEST
    return Response({'detail': str(exc)}, status=code)


class EventoLiturgicoViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Calendario de eventos. GET ?desde=YYYY-MM-DD&hasta=YYYY-MM-DD (máx. 100 días; sin paginar),
    ?capilla=, ?tipo=, ?estado=. Personal: su jurisdicción. FELIGRES: horarios de todas las capillas,
    sin intención ni solicitante. Crear/editar: roles de escritura. DELETE = cancelar (gobierno).
    """
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_escritura = ROLES_ESCRITURA
    roles_por_accion = {'destroy': ROLES_GOBIERNO, 'cancelar': ROLES_GOBIERNO}
    pagination_class = None

    def __init__(self, programar=get_programar_evento, editar=get_editar_evento, cancelar=get_cancelar_evento, **kwargs):
        super().__init__(**kwargs)
        self.programar_factory, self.editar_factory, self.cancelar_factory = programar, editar, cancelar

    def get_serializer_class(self):
        return EventoPublicoSerializer if _es_feligres(self.request.user) else EventoSerializer

    def get_queryset(self):
        user = self.request.user
        qs = EventoLiturgicoModel.objects.select_related('capilla', 'sacerdote', 'registrado_por')
        if _es_feligres(user):
            qs = qs.exclude(estado='CANCELADO')
        else:
            ids = capillas_en_jurisdiccion(user)
            if ids is not None:
                qs = qs.filter(capilla_id__in=ids)
        if self.action != 'list':
            return qs
        p = self.request.query_params
        hoy = timezone.localdate()
        desde = parse_date(p.get('desde', '')) or hoy.replace(day=1)
        hasta = parse_date(p.get('hasta', '')) or desde + timedelta(days=42)
        hasta = min(hasta, desde + timedelta(days=MAX_DIAS_RANGO))
        qs = qs.filter(fecha_hora_inicio__date__gte=desde, fecha_hora_inicio__date__lte=hasta)
        for campo in ('tipo', 'estado'):
            if p.get(campo):
                qs = qs.filter(**{campo: p[campo].upper()})
        if p.get('capilla'):
            qs = qs.filter(capilla_id=p['capilla'])
        return qs.order_by('fecha_hora_inicio')

    def _responder(self, evento_id, code=status.HTTP_200_OK):
        return Response(EventoSerializer(EventoLiturgicoModel.objects.get(pk=evento_id)).data, status=code)

    def create(self, request):
        s = EventoEscrituraSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                evento_id = self.programar_factory().ejecutar(
                    s.a_datos(), request.user, capillas_en_jurisdiccion(request.user))
        except EventoError as exc:
            return _error_http(exc)
        return self._responder(evento_id, status.HTTP_201_CREATED)

    def update(self, request, pk=None, partial=False):
        s = EventoEscrituraSerializer(data=request.data, partial=partial)
        s.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                evento_id = self.editar_factory().ejecutar(
                    pk, s.a_datos(), request.user, capillas_en_jurisdiccion(request.user))
        except EventoError as exc:
            return _error_http(exc)
        return self._responder(evento_id)

    def partial_update(self, request, pk=None):
        return self.update(request, pk, partial=True)

    @action(detail=True, methods=['post'])
    def cancelar(self, request, pk=None):
        s = CancelarEventoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                evento_id = self.cancelar_factory().ejecutar(
                    pk, s.validated_data['motivo'], request.user, capillas_en_jurisdiccion(request.user))
        except EventoError as exc:
            return _error_http(exc)
        return self._responder(evento_id)

    def destroy(self, request, pk=None):
        # Sin borrado físico: DELETE cancela el evento
        return self.cancelar(request, pk)
