from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.permissions import (
    ROLES_GOBIERNO, RolRequeridoPermission, capillas_en_jurisdiccion, exigir_roles_de_baja,
)
from apps.liturgia.adapters.secondary.repositories import ofrecer_tipos
from apps.liturgia.domain.evento import EventoError, EventoNoEncontradoError, SinJurisdiccionEventoError
from apps.liturgia.factories import get_cancelar_evento, get_editar_evento, get_programar_evento
from apps.liturgia.models import EventoLiturgicoModel, TipoEventoCapillaModel, TipoEventoModel
from apps.sacramentos.models import CapillaModel
from .serializers import (
    CancelarEventoSerializer, EventoEscrituraSerializer, EventoPublicoSerializer, EventoSerializer,
    TipoEventoCapillaSerializer, TipoEventoSerializer,
)

ROLES_ESCRITURA = ROLES_GOBIERNO | {'SACERDOTE', 'SECRETARIO'}
# Catálogo de tipos de evento y precios por capilla: solo administración (role-permissions.md)
ROLES_CATALOGO = {'SUPERADMIN', 'ADMINISTRADOR'}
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
    ?capilla=, ?tipo= (código del tipo), ?estado=. Personal: su jurisdicción. FELIGRES: horarios de todas las capillas,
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
        qs = EventoLiturgicoModel.objects.select_related(
            'capilla', 'sacerdote', 'registrado_por', 'tipo_evento_capilla__tipo_evento')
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
        if p.get('estado'):
            qs = qs.filter(estado=p['estado'].upper())
        if p.get('tipo'):
            qs = qs.filter(tipo_evento_capilla__tipo_evento__codigo=p['tipo'].upper())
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


class _BajaLogicaMixin:
    """DELETE = estado INACTIVO (sin borrado físico); pasar a INACTIVO por PATCH exige los roles de DELETE."""

    def perform_update(self, serializer):
        exigir_roles_de_baja(self.request, self, serializer)
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.estado = 'INACTIVO'
        instance.save(update_fields=['estado', 'updated_at'])
        return Response(self.get_serializer(instance).data, status=status.HTTP_200_OK)


class TipoEventoViewSet(_BajaLogicaMixin, viewsets.ModelViewSet):
    """
    Catálogo general de tipos de evento. Lectura: cualquier autenticado (?estado=, ?es_comun=true|false, ?search=).
    Crear/editar/dar de baja: SUPERADMIN y ADMINISTRADOR. Dar de baja solo deja de ofrecerlo; los eventos se conservan.
    Un tipo común nuevo (o que pasa a común) se ofrece en todas las capillas activas con su precio base.
    """
    serializer_class = TipoEventoSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_escritura = ROLES_CATALOGO
    roles_por_accion = {'destroy': ROLES_CATALOGO}
    pagination_class = None
    filter_backends = [filters.SearchFilter]
    search_fields = ['codigo', 'nombre']

    def get_queryset(self):
        qs = TipoEventoModel.objects.all()
        p = self.request.query_params
        if p.get('estado'):
            qs = qs.filter(estado=p['estado'].upper())
        if p.get('es_comun') in ('true', 'false'):
            qs = qs.filter(es_comun=p['es_comun'] == 'true')
        return qs

    def _ofrecer_si_comun(self, tipo):
        if tipo.es_comun and tipo.estado == 'ACTIVO':
            ofrecer_tipos([tipo], CapillaModel.objects.filter(estado='ACTIVA'))

    def perform_create(self, serializer):
        with transaction.atomic():
            self._ofrecer_si_comun(serializer.save())

    def perform_update(self, serializer):
        exigir_roles_de_baja(self.request, self, serializer)
        with transaction.atomic():
            self._ofrecer_si_comun(serializer.save())


class TipoEventoCapillaViewSet(_BajaLogicaMixin, viewsets.ModelViewSet):
    """
    Tipos de evento que ofrece cada capilla, con su precio. ?capilla=, ?estado=.
    Lectura: personal en su jurisdicción; FELIGRES ve las ofertas activas de todas las capillas.
    Crear/editar precio/dar de baja: SUPERADMIN y ADMINISTRADOR.
    """
    serializer_class = TipoEventoCapillaSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_escritura = ROLES_CATALOGO
    roles_por_accion = {'destroy': ROLES_CATALOGO}
    pagination_class = None

    def get_queryset(self):
        user = self.request.user
        qs = TipoEventoCapillaModel.objects.select_related('capilla', 'tipo_evento')
        if _es_feligres(user):
            qs = qs.filter(estado='ACTIVO', tipo_evento__estado='ACTIVO', capilla__estado='ACTIVA')
        else:
            ids = capillas_en_jurisdiccion(user)
            if ids is not None:
                qs = qs.filter(capilla_id__in=ids)
        p = self.request.query_params
        if p.get('capilla'):
            qs = qs.filter(capilla_id=p['capilla'])
        if p.get('estado'):
            qs = qs.filter(estado=p['estado'].upper())
        return qs.order_by('capilla__nombre', 'tipo_evento__nombre')
