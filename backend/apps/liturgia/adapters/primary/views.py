from datetime import timedelta

from django.db import transaction
from django.db.models import Exists, OuterRef, Prefetch
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import PermissionDenied
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.permissions import (
    ROLES_GOBIERNO, RolRequeridoPermission, capillas_en_jurisdiccion, exigir_roles_de_baja,
)
from apps.liturgia.adapters.secondary.intercambios import (
    ROLES_CELEBRANTES, DjangoIntercambioRepository, eventos_nuevos, intercambios_vigentes, marcar_eventos_vistos,
)
from apps.liturgia.adapters.secondary.repositories import capillas_publicas, codigo_libre, ofrecer_tipos
from apps.liturgia.domain.evento import EventoError, EventoNoEncontradoError, SinJurisdiccionEventoError
from apps.liturgia.domain.horarios import BloqueoConEventosError
from apps.liturgia.factories import (
    get_anular_pago, get_cancelar_evento, get_cancelar_reserva, get_consultar_disponibilidad, get_crear_reserva,
    get_editar_evento, get_programar_evento, get_registrar_pago, get_responder_intercambio, get_retirar_intercambio,
    get_solicitar_intercambio, get_verificar_bloqueo,
)
from apps.liturgia.adapters.secondary.repositories import ocupan
from apps.liturgia.domain.reservas import ReservaNoEncontradaError
from apps.liturgia.models import (
    BloqueoCalendarioModel, EventoLiturgicoModel, HorarioAtencionModel, HorarioMisaModel, IntercambioEventoModel,
    PagoReservaModel,
    ReservaEventoModel, TipoEventoCapillaModel, TipoEventoModel,
)
from apps.sacramentos.models import CapillaModel
from .serializers import (
    CapillaActivaSerializer,
    CancelarEventoSerializer, EventoAsignadoSerializer, EventoEscrituraSerializer, EventoPublicoSerializer, EventoSerializer,
    TipoEventoCapillaSerializer, TipoEventoSerializer, BloqueoSerializer, HorarioAtencionSerializer, HorarioMisaSerializer,
    EventosVistosSerializer, IntercambioSerializer, PedirIntercambioSerializer, AnularPagoSerializer, PagoCrearSerializer, PagoSerializer, ReservaCrearSerializer, ReservaEditarSerializer,
    ReservaSerializer,
)

# Personal que trabaja en la capilla. El SACERDOTE pertenece a la parroquia: no ve la agenda interna ni las reservas de
# una capilla (decisión 2026-12-24); los horarios los consulta en el calendario público.
ROLES_ESCRITURA = ROLES_GOBIERNO | {'SECRETARIO'}
ROLES_LECTURA = ROLES_ESCRITURA | {'FELIGRES'}
# Catálogo general de tipos de evento: solo administración, también para verlo (role-permissions.md)
ROLES_CATALOGO = {'SUPERADMIN', 'ADMINISTRADOR'}
# Tipos y precios de una capilla: administración en todas; párroco y rector en las suyas (decisiones 2026-12-25 y 26)
ROLES_OFERTAS = ROLES_CATALOGO | {'PARROCO', 'RECTOR'}
# Horarios, grilla de misas y bloqueos: administración en todo; párroco y rector en sus capillas
ROLES_HORARIOS = ROLES_GOBIERNO
MAX_DIAS_DISPONIBILIDAD = 31
MAX_DIAS_RANGO = 100


def _es_feligres(user):
    return not user.is_superuser and not user.groups.exclude(name='FELIGRES').exists()


def _error_http(exc):
    if isinstance(exc, BloqueoConEventosError):
        return Response({'detail': str(exc), 'eventos': exc.eventos}, status=status.HTTP_400_BAD_REQUEST)
    if isinstance(exc, SinJurisdiccionEventoError):
        code = status.HTTP_403_FORBIDDEN
    elif isinstance(exc, (EventoNoEncontradoError, ReservaNoEncontradaError)):
        code = status.HTTP_404_NOT_FOUND
    else:
        code = status.HTTP_400_BAD_REQUEST
    return Response({'detail': str(exc)}, status=code)


class EventoLiturgicoViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Calendario de eventos. GET ?desde=YYYY-MM-DD&hasta=YYYY-MM-DD (máx. 100 días; sin paginar),
    ?capilla=, ?tipo= (código del tipo), ?estado=. Personal: su jurisdicción. FELIGRES: horarios de todas las capillas,
    sin intenciones ni saldos. El listado omite los eventos que solo tienen solicitudes sin pago (bandeja de
    solicitudes: /reservas/?estado=SOLICITADA). Crear/editar: roles de escritura. DELETE = cancelar (gobierno).
    """
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_LECTURA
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
            'capilla', 'sacerdote', 'registrado_por', 'tipo_evento_capilla__tipo_evento').prefetch_related('reservas__pagos')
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
        qs = ocupan(qs.filter(fecha_hora_inicio__date__gte=desde, fecha_hora_inicio__date__lte=hasta))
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


def _eventos_asignados():
    return (EventoLiturgicoModel.objects.select_related('capilla', 'tipo_evento_capilla__tipo_evento')
            .prefetch_related('reservas', 'intercambios__solicitante', 'intercambios__destino'))


class EventosAsignadosViewSet(viewsets.GenericViewSet):
    """
    GET ?desde=&hasta= (por defecto, 30 días desde hoy; máx. 100): los eventos que celebra el sacerdote de la cuenta, en
    cualquier capilla. Solo los propios; incluye solicitudes sin pago (`por_confirmar`).
    GET {id}/sacerdotes/: a quiénes se lo puede pasar. POST {id}/intercambiar/ {sacerdote, mensaje}: se lo pide a uno; el
    evento cambia de sacerdote solo cuando el otro acepta.
    """
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = roles_escritura = ROLES_CELEBRANTES
    serializer_class = EventoAsignadoSerializer
    pagination_class = None
    lookup_value_regex = '[0-9a-f-]{36}'

    def list(self, request):
        if not request.user.persona_id:
            return Response([])
        p = request.query_params
        desde = parse_date(p.get('desde', '')) or timezone.localdate()
        hasta = min(parse_date(p.get('hasta', '')) or desde + timedelta(days=30), desde + timedelta(days=MAX_DIAS_RANGO))
        qs = (_eventos_asignados().filter(sacerdote_id=request.user.persona_id, fecha_hora_inicio__date__range=(desde, hasta))
              .exclude(estado='CANCELADO').order_by('fecha_hora_inicio'))
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=True, methods=['get'])
    def sacerdotes(self, request, pk=None):
        if not EventoLiturgicoModel.objects.filter(pk=pk, sacerdote__isnull=False, sacerdote_id=request.user.persona_id).exists():
            return Response({'detail': 'Evento no encontrado entre los suyos.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(DjangoIntercambioRepository().destinos(pk))

    @action(detail=True, methods=['post'])
    def intercambiar(self, request, pk=None):
        s = PedirIntercambioSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                get_solicitar_intercambio().ejecutar(pk, request.user.persona_id, str(s.validated_data['sacerdote']),
                                                     s.validated_data['mensaje'])
        except EventoError as exc:
            return _error_http(exc)
        return Response(self.get_serializer(_eventos_asignados().get(pk=pk)).data, status=status.HTTP_201_CREATED)


class IntercambiosViewSet(viewsets.GenericViewSet):
    """
    Avisos de la campana del sacerdote. GET: {'recibidos': le piden celebrar, 'respuestas': respondieron a sus pedidos y no
    lo ha visto, 'nuevos': eventos que le asignaron y no ha visto}. POST {id}/aceptar/ y {id}/rechazar/ (el que recibe), {id}/retirar/ (el que pidió), vistos/
    (respuestas) y eventos-vistos/ {eventos: [ids]}.
    """
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = roles_escritura = ROLES_CELEBRANTES
    serializer_class = IntercambioSerializer
    pagination_class = None
    lookup_value_regex = '[0-9a-f-]{36}'

    def list(self, request):
        persona = request.user.persona_id
        if not persona:
            return Response({'recibidos': [], 'respuestas': [], 'nuevos': []})
        con_datos = lambda qs: self.get_serializer(  # noqa: E731
            qs.select_related('solicitante', 'destino').prefetch_related(Prefetch('evento', _eventos_asignados())), many=True).data
        return Response({
            'recibidos': con_datos(intercambios_vigentes().filter(destino_id=persona)),
            'respuestas': con_datos(self._respuestas(persona).order_by('-updated_at')[:20]),
            'nuevos': EventoAsignadoSerializer(
                _eventos_asignados().filter(pk__in=eventos_nuevos(persona).values('pk')).order_by('fecha_hora_inicio'),
                many=True).data,
        })

    @staticmethod
    def _respuestas(persona):
        return IntercambioEventoModel.objects.filter(solicitante_id=persona, estado__in=('ACEPTADO', 'RECHAZADO'), visto=False)

    def _ejecutar(self, caso, *args):
        try:
            with transaction.atomic():
                caso.ejecutar(*args)
        except EventoError as exc:
            return _error_http(exc)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'])
    def aceptar(self, request, pk=None):
        return self._ejecutar(get_responder_intercambio(), pk, request.user.persona_id, True)

    @action(detail=True, methods=['post'])
    def rechazar(self, request, pk=None):
        return self._ejecutar(get_responder_intercambio(), pk, request.user.persona_id, False)

    @action(detail=True, methods=['post'])
    def retirar(self, request, pk=None):
        return self._ejecutar(get_retirar_intercambio(), pk, request.user.persona_id)

    @action(detail=False, methods=['post'])
    def vistos(self, request):
        if request.user.persona_id:
            self._respuestas(request.user.persona_id).update(visto=True)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['post'], url_path='eventos-vistos')
    def eventos_vistos(self, request):
        s = EventosVistosSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        if request.user.persona_id:
            marcar_eventos_vistos(request.user.persona_id, s.validated_data['eventos'])
        return Response(status=status.HTTP_204_NO_CONTENT)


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
    Catálogo general de tipos de evento (?estado=, ?es_comun=true|false, ?search=).
    Ver, crear, editar y dar de baja: SUPERADMIN y ADMINISTRADOR. Dar de baja solo deja de ofrecerlo; los eventos se conservan.
    Un tipo común nuevo (o que pasa a común) se ofrece en todas las capillas activas con su precio base.
    """
    serializer_class = TipoEventoSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = roles_escritura = ROLES_CATALOGO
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
    Editar precio y duración, y dar de baja: SUPERADMIN y ADMINISTRADOR; PARROCO y RECTOR en sus capillas.
    POST (habilitar un tipo del catálogo): solo SUPERADMIN y ADMINISTRADOR.
    POST nuevo-tipo/ {capilla, nombre, precio_base, ...}: crea un tipo que solo ofrece esa capilla.
    PATCH {id}/tipo/ {nombre, categoria, ...}: cambia el tipo; solo si ninguna otra capilla lo ofrece (`tipo_propio`).
    """
    serializer_class = TipoEventoCapillaSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_LECTURA
    roles_escritura = ROLES_OFERTAS
    roles_por_accion = {'destroy': ROLES_OFERTAS, 'create': ROLES_CATALOGO}
    pagination_class = None
    CAMPOS_TIPO = ('nombre', 'categoria', 'duracion_minutos', 'admite_varias_intenciones', 'precio_base', 'cuenta_contable')

    def _datos_tipo(self):
        return {c: self.request.data[c] for c in self.CAMPOS_TIPO if c in self.request.data}

    @action(detail=False, methods=['post'], url_path='nuevo-tipo')
    def nuevo_tipo(self, request):
        c = CapillaActivaSerializer(data=request.data)
        c.is_valid(raise_exception=True)
        capilla = c.validated_data['capilla']
        ids = capillas_en_jurisdiccion(request.user)
        if ids is not None and str(capilla.id) not in ids:
            raise PermissionDenied("No tiene jurisdicción sobre la capilla indicada.")
        s = TipoEventoSerializer(data={**self._datos_tipo(), 'es_comun': False,
                                       'codigo': codigo_libre(str(request.data.get('nombre') or ''))})
        s.is_valid(raise_exception=True)
        with transaction.atomic():
            tipo = s.save()
            oferta = TipoEventoCapillaModel.objects.create(capilla=capilla, tipo_evento=tipo, precio=tipo.precio_base)
        return Response(self.get_serializer(oferta).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['patch'])
    def tipo(self, request, pk=None):
        oferta = self.get_object()
        if oferta.tipo_evento.es_comun or oferta.tipo_compartido():
            return Response({'detail': 'Otras capillas usan este tipo: aquí solo puede cambiar su precio y duración.'},
                            status=status.HTTP_400_BAD_REQUEST)
        s = TipoEventoSerializer(oferta.tipo_evento, data=self._datos_tipo(), partial=True)
        s.is_valid(raise_exception=True)
        with transaction.atomic():
            tipo = s.save()
            if 'precio_base' in s.validated_data:
                oferta.precio = tipo.precio_base
            if 'duracion_minutos' in s.validated_data:
                oferta.duracion_minutos = None  # rige la del tipo
            oferta.save(update_fields=['precio', 'duracion_minutos', 'updated_at'])
        return Response(self.get_serializer(oferta).data)

    def get_queryset(self):
        user = self.request.user
        qs = TipoEventoCapillaModel.objects.select_related('capilla', 'tipo_evento').annotate(compartido=Exists(
            TipoEventoCapillaModel.objects.filter(tipo_evento=OuterRef('tipo_evento')).exclude(pk=OuterRef('pk'))))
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


class _HorarioCapillaViewSet(_BajaLogicaMixin, viewsets.ModelViewSet):
    """Base de horarios de atención y grilla de misas: ?capilla=, ?estado=. Escritura solo en sus capillas."""
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_LECTURA
    roles_escritura = ROLES_HORARIOS
    roles_por_accion = {'destroy': ROLES_HORARIOS}
    pagination_class = None
    modelo = None
    relacionados = ('capilla',)

    def get_queryset(self):
        user = self.request.user
        qs = self.modelo.objects.select_related(*self.relacionados)
        if _es_feligres(user):
            qs = qs.filter(estado='ACTIVO')
        else:
            ids = capillas_en_jurisdiccion(user)
            if ids is not None:
                qs = qs.filter(capilla_id__in=ids)
        p = self.request.query_params
        if p.get('capilla'):
            qs = qs.filter(capilla_id=p['capilla'])
        if p.get('estado'):
            qs = qs.filter(estado=p['estado'].upper())
        return qs

    def _verificar_capilla(self, capilla):
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None and str(capilla.id) not in ids:
            raise PermissionDenied("No tiene jurisdicción sobre la capilla indicada.")

    def perform_create(self, serializer):
        self._verificar_capilla(serializer.validated_data['capilla'])
        serializer.save()

    def perform_update(self, serializer):
        self._verificar_capilla(serializer.validated_data.get('capilla', serializer.instance.capilla))
        serializer.save()


class HorarioAtencionViewSet(_HorarioCapillaViewSet):
    """Franjas semanales de atención y descanso por capilla."""
    serializer_class = HorarioAtencionSerializer
    modelo = HorarioAtencionModel


class HorarioMisaViewSet(_HorarioCapillaViewSet):
    """Grilla de misas fijas por capilla (con precio especial de intención opcional)."""
    serializer_class = HorarioMisaSerializer
    modelo = HorarioMisaModel
    relacionados = ('capilla', 'tipo_evento_capilla__tipo_evento')


class BloqueoCalendarioViewSet(viewsets.ModelViewSet):
    """
    Feriados, retiros e indisponibilidades. ?desde=&hasta= (fechas), ?capilla= (incluye los de toda la parroquia),
    ?estado=. Crear/editar: administración en todo; párroco y rector solo en sus capillas (no toda la parroquia).
    Se impide si hay eventos programados en el rango (400 con la lista). DELETE = ANULADO.
    """
    serializer_class = BloqueoSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_LECTURA
    roles_escritura = ROLES_HORARIOS
    pagination_class = None

    def __init__(self, verificar=get_verificar_bloqueo, **kwargs):
        super().__init__(**kwargs)
        self.verificar_factory = verificar

    def get_queryset(self):
        from django.db.models import Q
        user = self.request.user
        qs = BloqueoCalendarioModel.objects.select_related('capilla', 'registrado_por')
        if _es_feligres(user):
            qs = qs.filter(estado='ACTIVO')
        else:
            ids = capillas_en_jurisdiccion(user)
            if ids is not None:
                qs = qs.filter(Q(capilla_id__in=ids) | Q(capilla__isnull=True))
        p = self.request.query_params
        if p.get('capilla'):
            qs = qs.filter(Q(capilla_id=p['capilla']) | Q(capilla__isnull=True))
        if p.get('estado'):
            qs = qs.filter(estado=p['estado'].upper())
        if parse_date(p.get('desde', '')):
            qs = qs.filter(fin__date__gte=parse_date(p['desde']))
        if parse_date(p.get('hasta', '')):
            qs = qs.filter(inicio__date__lte=parse_date(p['hasta']))
        return qs.order_by('inicio')

    def _guardar(self, request, instance=None, partial=False):
        s = self.get_serializer(instance, data=request.data, partial=partial)
        s.is_valid(raise_exception=True)
        v = {c: s.validated_data.get(c, getattr(instance, c, None)) for c in ('capilla', 'inicio', 'fin', 'estado')}
        user = request.user
        ids = capillas_en_jurisdiccion(user)
        try:
            if instance and ids is not None and (instance.capilla_id is None or str(instance.capilla_id) not in ids):
                raise SinJurisdiccionEventoError("No puede modificar este bloqueo.")
            if (v['estado'] or 'ACTIVO') == 'ACTIVO':
                capilla = v['capilla']
                self.verificar_factory().ejecutar(str(capilla.id) if capilla else None, v['inicio'], v['fin'], ids,
                                                  capilla.nombre if capilla else None)
            elif ids is not None and v['capilla'] is None:
                raise SinJurisdiccionEventoError("Solo la administración puede bloquear toda la parroquia.")
        except EventoError as exc:
            return _error_http(exc)
        guardado = s.save(registrado_por=user) if instance is None else s.save()
        return Response(self.get_serializer(guardado).data,
                        status=status.HTTP_201_CREATED if instance is None else status.HTTP_200_OK)

    def create(self, request, *args, **kwargs):
        return self._guardar(request)

    def update(self, request, *args, **kwargs):
        return self._guardar(request, self.get_object(), partial=kwargs.get('partial', False))

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        ids = capillas_en_jurisdiccion(request.user)
        if ids is not None and (instance.capilla_id is None or str(instance.capilla_id) not in ids):
            return Response({'detail': 'No puede anular este bloqueo.'}, status=status.HTTP_403_FORBIDDEN)
        instance.estado = 'ANULADO'
        instance.save(update_fields=['estado', 'updated_at'])
        return Response(self.get_serializer(instance).data)


class DisponibilidadViewSet(viewsets.ViewSet):
    """
    GET /disponibilidad/?capilla=&desde=YYYY-MM-DD&hasta=YYYY-MM-DD (máx. 31 días): espacios libres de la capilla
    (atención − descansos − bloqueos − eventos exclusivos − misas fijas), las misas fijas (las de varias intenciones
    siguen reservables) y los bloqueos. Cualquier usuario autenticado.
    """
    permission_classes = [IsAuthenticated]

    def __init__(self, consultar=get_consultar_disponibilidad, **kwargs):
        super().__init__(**kwargs)
        self.consultar_factory = consultar

    def list(self, request):
        from datetime import datetime, time
        p = request.query_params
        capilla = CapillaModel.objects.filter(pk=p.get('capilla')).first() if p.get('capilla') else None
        if not capilla:
            return Response({'capilla': ['Indique una capilla válida.']}, status=status.HTTP_400_BAD_REQUEST)
        desde = parse_date(p.get('desde', '')) or timezone.localdate()
        hasta = parse_date(p.get('hasta', '')) or desde + timedelta(days=6)
        if hasta < desde:
            return Response({'hasta': ['Debe ser igual o posterior a desde.']}, status=status.HTTP_400_BAD_REQUEST)
        hasta = min(hasta, desde + timedelta(days=MAX_DIAS_DISPONIBILIDAD - 1))
        inicio = timezone.make_aware(datetime.combine(desde, time.min))
        fin = timezone.make_aware(datetime.combine(hasta + timedelta(days=1), time.min))
        datos = self.consultar_factory().ejecutar(str(capilla.id), inicio, fin)
        return Response({'capilla': str(capilla.id), 'capilla_nombre': capilla.nombre,
                         'desde': desde.isoformat(), 'hasta': hasta.isoformat(), **datos})


class ReservaViewSet(viewsets.ModelViewSet):
    """
    Reservas (intenciones y solicitudes) de eventos. ?evento=, ?estado= (PAGO_PARCIAL = informe de anticipos con saldo),
    ?capilla=, ?desde=&hasta= (fecha del evento). Personal: su jurisdicción; FELIGRES: crea solicitudes WEB y ve solo
    las suyas. Pagos: GET/POST /reservas/{id}/pagos/ (personal). DELETE = cancelar (sin pagos válidos).
    """
    serializer_class = ReservaSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_LECTURA
    roles_escritura = ROLES_ESCRITURA | {'FELIGRES'}
    roles_por_accion = {'partial_update': ROLES_ESCRITURA, 'update': ROLES_ESCRITURA, 'pagos': ROLES_ESCRITURA}
    http_method_names = ['get', 'post', 'patch', 'delete']
    pagination_class = None

    def __init__(self, crear=get_crear_reserva, cancelar=get_cancelar_reserva, registrar_pago=get_registrar_pago, **kwargs):
        super().__init__(**kwargs)
        self.crear_factory, self.cancelar_factory, self.pago_factory = crear, cancelar, registrar_pago

    def get_queryset(self):
        user = self.request.user
        qs = (ReservaEventoModel.objects
              .select_related('evento__capilla', 'tipo_evento_capilla__tipo_evento', 'registrado_por')
              .prefetch_related('pagos'))
        if _es_feligres(user):
            qs = qs.filter(usuario=user)
        else:
            ids = capillas_en_jurisdiccion(user)
            if ids is not None:
                qs = qs.filter(evento__capilla_id__in=ids)
        p = self.request.query_params
        for param, campo in (('evento', 'evento_id'), ('capilla', 'evento__capilla_id')):
            if p.get(param):
                qs = qs.filter(**{campo: p[param]})
        if p.get('estado'):
            qs = qs.filter(estado=p['estado'].upper())
        if parse_date(p.get('desde', '')):
            qs = qs.filter(evento__fecha_hora_inicio__date__gte=parse_date(p['desde']))
        if parse_date(p.get('hasta', '')):
            qs = qs.filter(evento__fecha_hora_inicio__date__lte=parse_date(p['hasta']))
        return qs.order_by('evento__fecha_hora_inicio', 'created_at')

    def _responder(self, reserva_id, code=status.HTTP_200_OK):
        return Response(ReservaSerializer(self.get_queryset().model.objects.get(pk=reserva_id)).data, status=code)

    def create(self, request, *args, **kwargs):
        user = request.user
        feligres = _es_feligres(user)
        nombre = (user.get_full_name() or user.username).upper() if feligres else None
        s = ReservaCrearSerializer(data=request.data, context={'nombre_por_defecto': nombre})
        s.is_valid(raise_exception=True)
        datos = s.a_datos()
        if feligres:
            # Solo en capillas publicadas en el calendario; por la web o enviada por WhatsApp
            capilla_id = datos['capilla_id'] or (str(s.validated_data['evento'].capilla_id) if s.validated_data.get('evento') else None)
            if capilla_id not in {str(c.id) for c in capillas_publicas()}:
                return Response({'detail': 'La capilla no recibe reservas en línea.'}, status=status.HTTP_400_BAD_REQUEST)
            datos.update(origen='WHATSAPP' if datos['origen'] == 'WHATSAPP' else 'WEB', usuario_id=user.id, persona_id=None)
        try:
            with transaction.atomic():
                reserva_id = self.crear_factory().ejecutar(datos, user, capillas_en_jurisdiccion(user), feligres)
        except EventoError as exc:
            return _error_http(exc)
        return self._responder(reserva_id, status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        s = ReservaEditarSerializer(self.get_object(), data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return self._responder(s.instance.pk)

    def destroy(self, request, *args, **kwargs):
        reserva = self.get_object()
        user = request.user
        motivo = str(request.data.get('motivo', '') if hasattr(request, 'data') else '').strip().upper()
        try:
            with transaction.atomic():
                self.cancelar_factory().ejecutar(reserva.pk, motivo, capillas_en_jurisdiccion(user),
                                                 propietario_id=user.id if _es_feligres(user) else None)
        except EventoError as exc:
            return _error_http(exc)
        return self._responder(reserva.pk)

    @action(detail=True, methods=['get', 'post'])
    def pagos(self, request, pk=None):
        reserva = self.get_object()
        if request.method == 'GET':
            return Response(PagoSerializer(reserva.pagos.select_related('registrado_por', 'anulado_por'), many=True).data)
        s = PagoCrearSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        datos = {**s.validated_data, 'nro_recibo': _mayus_texto(s.validated_data.get('nro_recibo'))}
        try:
            with transaction.atomic():
                pago_id = self.pago_factory().ejecutar(reserva.pk, datos, request.user, capillas_en_jurisdiccion(request.user))
        except EventoError as exc:
            return _error_http(exc)
        return Response({'pago': PagoSerializer(PagoReservaModel.objects.get(pk=pago_id)).data,
                         'reserva': ReservaSerializer(ReservaEventoModel.objects.get(pk=reserva.pk)).data},
                        status=status.HTTP_201_CREATED)


def _mayus_texto(valor):
    return (valor or '').strip().upper()


class PagoReservaViewSet(viewsets.ReadOnlyModelViewSet):
    """Pagos de reservas (?reserva=). Anular: POST /pagos/{id}/anular/ {motivo}, solo gobierno en su jurisdicción."""
    serializer_class = PagoSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_ESCRITURA
    roles_por_accion = {'anular': ROLES_GOBIERNO}
    pagination_class = None

    def __init__(self, anular=get_anular_pago, **kwargs):
        super().__init__(**kwargs)
        self.anular_factory = anular

    def get_queryset(self):
        qs = PagoReservaModel.objects.select_related('registrado_por', 'anulado_por')
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None:
            qs = qs.filter(reserva__evento__capilla_id__in=ids)
        if self.request.query_params.get('reserva'):
            qs = qs.filter(reserva_id=self.request.query_params['reserva'])
        return qs

    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        s = AnularPagoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                self.anular_factory().ejecutar(pk, _mayus_texto(s.validated_data['motivo']), request.user,
                                               capillas_en_jurisdiccion(request.user))
        except EventoError as exc:
            return _error_http(exc)
        pago = PagoReservaModel.objects.get(pk=pk)
        return Response({'pago': PagoSerializer(pago).data,
                         'reserva': ReservaSerializer(ReservaEventoModel.objects.get(pk=pago.reserva_id)).data})
