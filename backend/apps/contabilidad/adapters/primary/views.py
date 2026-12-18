"""
Contabilidad: plan de cuentas, libro diario (movimientos), cierres mensuales e informes.
Lectura y registro: SUPERADMIN/ADMINISTRADOR en todo; PARROCO, RECTOR y SECRETARIO en sus capillas.
Anular: SUPERADMIN a RECTOR. Cerrar mes: SUPERADMIN a RECTOR; reabrir: SUPERADMIN y ADMINISTRADOR.
SACERDOTE y FELIGRES sin acceso.
"""
from datetime import date

from django.db import transaction
from django.http import HttpResponse
from django.db.models import Count, F, Q
from django.db.models.functions import ExtractMonth
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.permissions import ROLES_GOBIERNO, RolRequeridoPermission, capillas_en_jurisdiccion
from apps.contabilidad.adapters.secondary.repositories import informe_mensual, movimientos_validos, saldo_antes, suma
from apps.contabilidad.domain.contabilidad import (
    ContabilidadError, MovimientoNoEncontradoError, orden_codigo,
)
from apps.contabilidad.adapters.primary.excel import MESES, libro_diario_xlsx
from apps.contabilidad.factories import get_anular_movimiento, get_cerrar_mes, get_reabrir_mes, get_registrar_movimiento
from apps.contabilidad.models import CierreMensualModel, CuentaContableModel, MovimientoContableModel
from .serializers import (
    CerrarMesSerializer, CierreSerializer, CuentaContableSerializer, MovimientoCrearSerializer, MovimientoSerializer,
)

ROLES_ADMIN = {'SUPERADMIN', 'ADMINISTRADOR'}
ROLES_CONTABILIDAD = ROLES_GOBIERNO | {'SECRETARIO'}
MAX_DIAS_LIBRO = 366


def _error_http(exc):
    code = status.HTTP_404_NOT_FOUND if isinstance(exc, MovimientoNoEncontradoError) else status.HTTP_400_BAD_REQUEST
    return Response({'detail': str(exc)}, status=code)


class _Jurisdiccion:
    """Filtro por ?capilla= dentro de la jurisdicción del usuario."""
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_CONTABILIDAD

    def capillas(self):
        """(capilla pedida o None, ids permitidos o None = todas)."""
        ids = capillas_en_jurisdiccion(self.request.user)
        capilla = self.request.query_params.get('capilla') or None
        if capilla and ids is not None and capilla not in ids:
            raise PermissionDenied('La capilla está fuera de su jurisdicción.')
        return capilla, ids

    def rango(self):
        p = self.request.query_params
        hoy = timezone.localdate()
        desde = parse_date(p.get('desde', '')) or hoy.replace(day=1)
        hasta = parse_date(p.get('hasta', '')) or hoy
        if hasta < desde or (hasta - desde).days > MAX_DIAS_LIBRO:
            raise ValidationError({'hasta': [f'Rango no válido (máximo {MAX_DIAS_LIBRO} días).']})
        return desde, hasta

    def anio_mes(self):
        p = self.request.query_params
        hoy = timezone.localdate()
        try:
            return int(p.get('anio') or hoy.year), int(p.get('mes') or hoy.month)
        except ValueError:
            raise ValidationError({'anio': ['Año o mes no válido.']})


class CuentaContableViewSet(_Jurisdiccion, viewsets.ModelViewSet):
    """Plan de cuentas. ?tipo=INGRESO|EGRESO ?estado=. Escritura: administración. DELETE = INACTIVA."""
    serializer_class = CuentaContableSerializer
    roles_escritura = ROLES_ADMIN
    http_method_names = ['get', 'post', 'patch', 'delete']
    pagination_class = None

    def get_queryset(self):
        qs = CuentaContableModel.objects.all()
        for campo in ('tipo', 'estado'):
            if self.request.query_params.get(campo):
                qs = qs.filter(**{campo: self.request.query_params[campo].upper()})
        return sorted(qs, key=lambda c: orden_codigo(c.codigo))

    def get_object(self):
        obj = CuentaContableModel.objects.filter(pk=self.kwargs['pk']).first()
        if not obj:
            raise MovimientoNoEncontradoError('Cuenta no encontrada.')
        return obj

    def handle_exception(self, exc):
        return _error_http(exc) if isinstance(exc, ContabilidadError) else super().handle_exception(exc)

    def destroy(self, request, *args, **kwargs):
        cuenta = self.get_object()
        cuenta.estado = 'INACTIVA'
        cuenta.save(update_fields=['estado', 'updated_at'])
        return Response(self.get_serializer(cuenta).data)


class MovimientoViewSet(_Jurisdiccion, viewsets.ModelViewSet):
    """
    Libro diario: ?capilla= ?desde= ?hasta= (por defecto el mes actual) ?tipo= ?cuenta= ?estado= ?origen=.
    POST = ingreso o egreso manual. DELETE (con motivo) = anular. Sin edición: un error se anula y se registra de nuevo.
    """
    serializer_class = MovimientoSerializer
    roles_escritura = ROLES_CONTABILIDAD
    roles_por_accion = {'destroy': ROLES_GOBIERNO}
    http_method_names = ['get', 'post', 'delete']
    pagination_class = None

    def __init__(self, registrar=get_registrar_movimiento, anular=get_anular_movimiento, **kwargs):
        super().__init__(**kwargs)
        self.registrar_factory, self.anular_factory = registrar, anular

    def get_queryset(self):
        qs = MovimientoContableModel.objects.select_related('capilla', 'cuenta', 'registrado_por', 'anulado_por')
        capilla, ids = self.capillas()
        if capilla:
            qs = qs.filter(capilla_id=capilla)
        elif ids is not None:
            qs = qs.filter(capilla_id__in=ids)
        if self.action != 'list':
            return qs
        desde, hasta = self.rango()
        qs = qs.filter(fecha__range=(desde, hasta))
        p = self.request.query_params
        for param, campo in (('tipo', 'tipo'), ('estado', 'estado'), ('origen', 'origen')):
            if p.get(param):
                qs = qs.filter(**{campo: p[param].upper()})
        if p.get('cuenta'):
            qs = qs.filter(cuenta_id=p['cuenta'])
        return qs.order_by('fecha', 'created_at')

    def create(self, request, *args, **kwargs):
        s = MovimientoCrearSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                pk = self.registrar_factory().ejecutar(s.a_datos(), request.user, capillas_en_jurisdiccion(request.user))
        except ContabilidadError as exc:
            return _error_http(exc)
        return Response(MovimientoSerializer(MovimientoContableModel.objects.get(pk=pk)).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        motivo = str(request.data.get('motivo', '')).strip().upper()
        try:
            with transaction.atomic():
                self.anular_factory().ejecutar(kwargs['pk'], motivo, request.user, capillas_en_jurisdiccion(request.user))
        except ContabilidadError as exc:
            return _error_http(exc)
        return Response(MovimientoSerializer(MovimientoContableModel.objects.get(pk=kwargs['pk'])).data)


class CierreMensualViewSet(_Jurisdiccion, viewsets.ReadOnlyModelViewSet):
    """GET ?capilla= ?anio=. POST /cerrar/ {capilla, anio, mes}. POST /reabrir/ {capilla, anio, mes} (administración)."""
    serializer_class = CierreSerializer
    roles_por_accion = {'cerrar': ROLES_GOBIERNO, 'reabrir': ROLES_ADMIN}
    pagination_class = None

    def get_queryset(self):
        qs = CierreMensualModel.objects.select_related('capilla', 'cerrado_por')
        capilla, ids = self.capillas()
        if capilla:
            qs = qs.filter(capilla_id=capilla)
        elif ids is not None:
            qs = qs.filter(capilla_id__in=ids)
        if self.request.query_params.get('anio'):
            qs = qs.filter(anio=self.request.query_params['anio'])
        return qs

    def _mes(self, request, caso):
        s = CerrarMesSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        ids = capillas_en_jurisdiccion(request.user)
        try:
            with transaction.atomic():
                pk = caso(d, ids)
        except ContabilidadError as exc:
            return _error_http(exc)
        return Response(CierreSerializer(CierreMensualModel.objects.get(pk=pk)).data)

    @action(detail=False, methods=['post'])
    def cerrar(self, request):
        return self._mes(request, lambda d, ids: get_cerrar_mes().ejecutar(d['capilla'], d['anio'], d['mes'], request.user, ids))

    @action(detail=False, methods=['post'])
    def reabrir(self, request):
        return self._mes(request, lambda d, ids: get_reabrir_mes().ejecutar(d['capilla'], d['anio'], d['mes'], request.user))


class InformeViewSet(_Jurisdiccion, viewsets.ViewSet):
    """
    /informes/mensual/?capilla=&anio=&mes=   cuentas mensuales (saldo mes anterior, ingresos y egresos por cuenta, saldo)
    /informes/anual/?capilla=&anio=          ingresos y egresos por mes
    /informes/por-tipo/?capilla=&desde=&hasta= ingresos de reservas por tipo de evento
    /informes/excel/?capilla=&anio=[&mes=]   .xlsx con el formato del libro diario (una hoja por mes)
    Sin ?capilla=: todas las capillas de la jurisdicción.
    """

    def _movimientos(self):
        capilla, ids = self.capillas()
        return capilla, ids, movimientos_validos(capilla, ids)

    @action(detail=False)
    def mensual(self, request):
        capilla, ids = self.capillas()
        anio, mes = self.anio_mes()
        try:
            informe = informe_mensual(anio, mes, capilla, ids)
        except ContabilidadError as exc:
            return _error_http(exc)
        cierre = CierreMensualModel.objects.filter(capilla_id=capilla, anio=anio, mes=mes).first() if capilla else None
        return Response({'anio': anio, 'mes': mes, 'capilla': capilla, **informe,
                         'cierre': CierreSerializer(cierre).data if cierre else None})

    @action(detail=False)
    def anual(self, request):
        capilla, ids, qs = self._movimientos()
        anio, _ = self.anio_mes()
        filas = {f['m']: f for f in qs.filter(fecha__year=anio).annotate(m=ExtractMonth('fecha')).values('m').annotate(
            ingresos=suma(Q(tipo='INGRESO')), egresos=suma(Q(tipo='EGRESO')))}
        saldo = saldo_antes(date(anio, 1, 1), capilla, ids)
        meses = []
        for m in range(1, 13):
            f = filas.get(m, {'ingresos': 0, 'egresos': 0})
            saldo += f['ingresos'] - f['egresos']
            meses.append({'mes': m, 'ingresos': f['ingresos'], 'egresos': f['egresos'], 'saldo': saldo})
        return Response({'anio': anio, 'capilla': capilla, 'meses': meses})

    @action(detail=False, url_path='por-tipo')
    def por_tipo(self, request):
        _, _, qs = self._movimientos()
        desde, hasta = self.rango()
        filas = (qs.filter(origen='RESERVA', fecha__range=(desde, hasta))
                 .values(tipo=F('reserva__tipo_evento_capilla__tipo_evento__nombre'))
                 .annotate(cantidad=Count('id'), total=suma(Q())).order_by('-total'))
        return Response({'desde': desde, 'hasta': hasta, 'tipos': list(filas)})

    @action(detail=False)
    def excel(self, request):
        capilla, _ = self.capillas()
        if not capilla:
            raise ValidationError({'capilla': ['Elija una capilla para exportar su libro diario.']})
        p = request.query_params
        try:
            anio = int(p.get('anio') or timezone.localdate().year)
            meses = [int(p['mes'])] if p.get('mes') else list(range(1, 13))
            contenido = libro_diario_xlsx(capilla, anio, meses)
        except (ValueError, ContabilidadError):
            raise ValidationError({'anio': ['Año o mes no válido.']})
        nombre = f"LIBRO DIARIO {anio}{' ' + MESES[meses[0] - 1] if len(meses) == 1 else ''}.xlsx"
        r = HttpResponse(contenido, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        r['Content-Disposition'] = f'attachment; filename="{nombre}"'
        return r
