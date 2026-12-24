"""Cifras del dashboard: sacramentos, archivo, agenda y contabilidad de la jurisdicción del usuario."""
from datetime import date
from uuid import UUID

from django.db.models import Count, Q, Sum
from django.db.models.functions import ExtractMonth, ExtractYear
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.permissions import ROLES_GOBIERNO, RolRequeridoPermission, capillas_en_jurisdiccion
from apps.sacramentos.models import (
    CapillaModel, ImpresionCertificadoModel, LibroSacramentalModel, NotaMarginalModel, PartidaBaseModel,
)

TIPOS = ('BAUTISMO', 'COMUNION', 'CONFIRMACION', 'MATRIMONIO')
# Antes de 1900 no hay libros en la parroquia: una fecha anterior (o futura) es un error de digitación
PRIMERA_FECHA = date(1900, 1, 1)


def _mismo_dia(d, anio):
    """El mismo día en otro año; el 29 de febrero pasa al 28."""
    try:
        return d.replace(year=anio)
    except ValueError:
        return date(anio, 2, 28)


def _grupo_ingreso(cuenta):
    """Agrupa las cuentas de ingreso por su nombre en el plan de cuentas."""
    if cuenta.startswith('MISA'):
        return 'MISAS'
    if cuenta.startswith('CERTIFICADO'):
        return 'CERTIFICADOS'
    if cuenta.startswith(('BAUTISMO', 'MATRIMONIO', 'CONFIRMACI', 'COMUNI', 'PRIMERA COMUNI')):
        return 'SACRAMENTOS'
    return 'OTROS'


class EstadisticasViewSet(viewsets.ViewSet):
    """
    GET /estadisticas/?anio=&capilla=: cifras del dashboard, siempre dentro de la jurisdicción del usuario.
    El año en curso se compara con el año anterior hasta el mismo día. Las partidas con fecha imposible quedan
    fuera de las series y se cuentan en `revisar`. `finanzas` es null para quien no accede a contabilidad.
    Solo lectura del personal que trabaja en una capilla (SACERDOTE y FELIGRES no tienen dashboard).
    """
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_GOBIERNO | {'SECRETARIO'}

    def _parametros(self, request, hoy):
        ids = capillas_en_jurisdiccion(request.user)
        capilla = request.query_params.get('capilla')
        if capilla:
            try:
                capilla = str(UUID(capilla))
            except ValueError:
                raise ValidationError({'capilla': ['Capilla no válida.']})
            if ids is not None and capilla not in ids:
                raise PermissionDenied('La capilla está fuera de su jurisdicción.')
        try:
            anio = int(request.query_params.get('anio') or hoy.year)
        except ValueError:
            raise ValidationError({'anio': ['Año no válido.']})
        if not PRIMERA_FECHA.year <= anio <= hoy.year:
            raise ValidationError({'anio': [f'El año debe estar entre {PRIMERA_FECHA.year} y {hoy.year}.']})
        return anio, ids, ({capilla} if capilla else ids)

    def list(self, request):
        from apps.contabilidad.adapters.primary.views import ROLES_CONTABILIDAD
        from apps.contabilidad.models import MovimientoContableModel
        from apps.liturgia.adapters.secondary.repositories import ocupan
        from apps.liturgia.models import EventoLiturgicoModel, ReservaEventoModel

        ahora = timezone.now()
        hoy = timezone.localdate()
        anio, permitidas, ids = self._parametros(request, hoy)
        corte = hoy if anio == hoy.year else date(anio, 12, 31)
        rangos = {
            'actual': (date(anio, 1, 1), corte),
            'anterior': (date(anio - 1, 1, 1), _mismo_dia(corte, anio - 1)),
        }
        ve_finanzas = request.user.is_superuser or request.user.groups.filter(name__in=ROLES_CONTABILIDAD).exists()

        def de(qs, campo, capillas=ids):
            return qs if capillas is None else qs.filter(**{f'{campo}__in': capillas})

        partidas = de(PartidaBaseModel.objects.all(), 'libro__capilla_id')
        activas = partidas.exclude(estado_partida='ANULADA')
        en_rango = activas.filter(fecha_sacramento__range=(PRIMERA_FECHA, hoy))

        por_tipo = dict(activas.values_list('libro__tipo_sacramento').annotate(n=Count('id')))
        por_anio = {}
        for a, tipo, n in (en_rango.annotate(a=ExtractYear('fecha_sacramento'))
                           .values_list('a', 'libro__tipo_sacramento').annotate(n=Count('id'))):
            por_anio.setdefault(a, {})[tipo] = n
        por_mes = [{'mes': m, **dict.fromkeys(TIPOS, 0)} for m in range(1, 13)]
        for m, tipo, n in (en_rango.filter(fecha_sacramento__range=rangos['actual'])
                           .annotate(m=ExtractMonth('fecha_sacramento'))
                           .values_list('m', 'libro__tipo_sacramento').annotate(n=Count('id'))):
            por_mes[m - 1][tipo] = n
        previas = dict(en_rango.filter(fecha_sacramento__range=rangos['anterior'])
                       .values_list('libro__tipo_sacramento').annotate(n=Count('id')))

        fecha_mala = Q(fecha_sacramento__lt=PRIMERA_FECHA) | Q(fecha_sacramento__gt=hoy)
        vigente = ~Q(estado_partida='ANULADA')
        control = partidas.aggregate(
            anuladas=Count('id', filter=Q(estado_partida='ANULADA')),
            # Las importaciones no son trabajo del mes: solo cuenta lo digitado en el sistema
            registradas_mes=Count('id', filter=Q(legacy_source__isnull=True, created_at__year=hoy.year,
                                                 created_at__month=hoy.month)),
            fecha_imposible=Count('id', filter=vigente & fecha_mala),
            sin_celebrante=Count('id', filter=vigente & Q(sacerdote_celebrante__isnull=True)),
            sin_certificador=Count('id', filter=vigente & Q(sacerdote_certificador__isnull=True)),
        )
        libros = de(LibroSacramentalModel.objects.all(), 'capilla_id')
        impresiones = de(ImpresionCertificadoModel.objects.all(), 'partida__libro__capilla_id')

        # Subconsulta: ocupan() ya agrupa por evento y no se puede volver a agrupar encima
        celebraciones = de(EventoLiturgicoModel.objects.filter(
            pk__in=ocupan(EventoLiturgicoModel.objects.exclude(estado='CANCELADO')).order_by().values('pk'),
            fecha_hora_inicio__date__range=rangos['actual'], fecha_hora_inicio__lte=ahora), 'capilla_id')
        tipos_evento = dict(celebraciones.order_by().values_list('tipo_evento_capilla__tipo_evento__nombre')
                            .annotate(n=Count('id')))
        reservas = de(ReservaEventoModel.objects.all(), 'evento__capilla_id')
        parciales = reservas.filter(estado='PAGO_PARCIAL')
        pagado = parciales.aggregate(s=Sum('pagos__monto', filter=Q(pagos__estado='VALIDO')))['s'] or 0

        movimientos = de(MovimientoContableModel.objects.filter(estado='VALIDO', fecha__lte=hoy), 'capilla_id')
        # Opciones de los filtros: años y capillas con registros
        anios = set(por_anio) | {hoy.year}
        con_datos = set(LibroSacramentalModel.objects.values_list('capilla_id', flat=True).distinct())
        con_datos |= set(EventoLiturgicoModel.objects.order_by().values_list('capilla_id', flat=True).distinct())
        if ve_finanzas:
            anios |= {d.year for d in movimientos.order_by().dates('fecha', 'year')}
            con_datos |= set(MovimientoContableModel.objects.order_by().values_list('capilla_id', flat=True).distinct())
        capillas = de(CapillaModel.objects.filter(id__in=con_datos), 'id', permitidas).order_by('nombre')

        return Response({
            'anio': anio,
            'comparado_hasta': rangos['anterior'][1],
            'anios': sorted((a for a in anios if a >= PRIMERA_FECHA.year), reverse=True),
            'capillas': list(capillas.values('id', 'nombre')),
            'totales': {
                'bautismos': por_tipo.get('BAUTISMO', 0),
                'matrimonios': por_tipo.get('MATRIMONIO', 0),
                'comuniones': por_tipo.get('COMUNION', 0),
                'confirmaciones': por_tipo.get('CONFIRMACION', 0),
                'anuladas': control['anuladas'],
                'libros_abiertos': libros.filter(estado='ABIERTO').count(),
                'libros': libros.count(),
                'notas_marginales': de(NotaMarginalModel.objects.all(),
                                       'partida_bautismo__partida__libro__capilla_id').count(),
                'registradas_mes': control['registradas_mes'],
                'certificados_impresos': impresiones.count(),
            },
            'por_mes': por_mes,
            'anterior': {t: previas.get(t, 0) for t in TIPOS},
            'por_anio': [{'anio': a, **por_anio[a]} for a in sorted(por_anio)],
            'revisar': {k: control[k] for k in ('fecha_imposible', 'sin_celebrante', 'sin_certificador')},
            'agenda': {
                'celebraciones': [{'tipo': t, 'total': n}
                                  for t, n in sorted(tipos_evento.items(), key=lambda x: (-x[1], x[0]))],
                'solicitudes': reservas.filter(estado='SOLICITADA', evento__fecha_hora_inicio__gte=ahora)
                                       .exclude(evento__estado='CANCELADO').count(),
                'pagos_parciales': parciales.count(),
                'por_cobrar': (parciales.aggregate(s=Sum('monto_total'))['s'] or 0) - pagado,
            },
            'finanzas': self._finanzas(movimientos, rangos) if ve_finanzas else None,
        })

    @staticmethod
    def _finanzas(movimientos, rangos):
        meses = [{'mes': m, 'ingresos': 0, 'egresos': 0} for m in range(1, 13)]
        grupos = dict.fromkeys(('MISAS', 'SACRAMENTOS', 'CERTIFICADOS', 'OTROS'), 0)
        for m, tipo, cuenta, total in (
                movimientos.filter(fecha__range=rangos['actual']).order_by().annotate(m=ExtractMonth('fecha'))
                .values_list('m', 'tipo', 'cuenta__nombre').annotate(total=Sum('monto'))):
            meses[m - 1]['ingresos' if tipo == 'INGRESO' else 'egresos'] += total
            if tipo == 'INGRESO':
                grupos[_grupo_ingreso(cuenta)] += total
        previo = dict(movimientos.filter(fecha__range=rangos['anterior']).order_by()
                      .values_list('tipo').annotate(total=Sum('monto')))
        return {
            'meses': meses,
            'ingresos': sum(m['ingresos'] for m in meses),
            'egresos': sum(m['egresos'] for m in meses),
            'ingresos_anterior': previo.get('INGRESO', 0),
            'egresos_anterior': previo.get('EGRESO', 0),
            'ingresos_por_grupo': grupos,
        }
