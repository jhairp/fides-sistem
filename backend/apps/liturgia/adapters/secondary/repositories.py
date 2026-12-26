from datetime import datetime, timedelta

from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.utils import timezone
from django.utils.text import slugify

from apps.liturgia.domain.evento import orden_celebrantes
from apps.liturgia.domain.publico import ROLES_CLERO, faltantes_calendario
from apps.liturgia.domain.reservas import ESTADOS_CON_PAGO
from apps.liturgia.ports.evento_repository_port import EventoRepositoryPort
from apps.liturgia.ports.reserva_ports import NotificadorContablePort, ReservaRepositoryPort
from apps.sacramentos.adapters.secondary.sacerdotes import vinculo_sacerdote
from apps.sacramentos.models import CapillaModel, PersonaModel
from .models import (
    BloqueoCalendarioModel, EventoLiturgicoModel, HorarioAtencionModel, HorarioMisaModel, PagoReservaModel,
    ReservaEventoModel, TipoEventoCapillaModel, TipoEventoModel,
)

CAMPOS = ('capilla_id', 'tipo_evento_capilla_id', 'titulo', 'duracion_minutos',
          'sacerdote_id', 'estado', 'observaciones')


def ocupan(qs):
    """
    Eventos que apartan su horario. Una solicitud sin pago no aparta el espacio: se excluyen los eventos programados
    por una solicitud (creo_evento) mientras ninguna de sus reservas tenga pago. Los eventos que programó el personal
    siempre apartan, aunque tengan intenciones pendientes.
    """
    return qs.annotate(
        _solicitud=Count('reservas', filter=Q(reservas__creo_evento=True) & ~Q(reservas__estado='CANCELADA'), distinct=True),
        _pagadas=Count('reservas', filter=Q(reservas__estado__in=ESTADOS_CON_PAGO), distinct=True),
    ).filter(Q(_solicitud=0) | Q(_pagadas__gt=0))


class DjangoEventoRepository(EventoRepositoryPort):
    def obtener(self, evento_id):
        e = EventoLiturgicoModel.objects.filter(pk=evento_id).first()
        if not e:
            return None
        datos = {c: getattr(e, c) for c in CAMPOS}
        datos['capilla_id'] = str(e.capilla_id)
        datos['tipo_evento_capilla_id'] = str(e.tipo_evento_capilla_id)
        datos['sacerdote_id'] = str(e.sacerdote_id) if e.sacerdote_id else None
        datos['inicio'] = e.fecha_hora_inicio
        datos['fin'] = e.fecha_hora_fin
        return datos

    def oferta_tipo(self, tipo_evento_capilla_id):
        f = TipoEventoCapillaModel.objects.select_related('tipo_evento').filter(pk=tipo_evento_capilla_id).first()
        if not f:
            return None
        return {'capilla_id': str(f.capilla_id), 'nombre': f.tipo_evento.nombre, 'duracion_minutos': f.duracion_efectiva,
                'activo': f.estado == 'ACTIVO' and f.tipo_evento.estado == 'ACTIVO', 'categoria': f.tipo_evento.categoria,
                'admite_varias': f.tipo_evento.admite_varias_intenciones}

    def vinculo_sacerdote(self, capilla_id, sacerdote_id):
        return vinculo_sacerdote(capilla_id, sacerdote_id)

    def sacerdote_activo(self, sacerdote_id):
        return PersonaModel.objects.filter(pk=sacerdote_id, estado='ACTIVO').exists()

    def celebrantes(self, capilla_id):
        capilla = CapillaModel.objects.get(pk=capilla_id)
        cuentas = capilla.usuarios_asignados.filter(is_active=True, persona__estado='ACTIVO').order_by('id')
        return [str(p) for rol in orden_celebrantes(capilla.es_sede_principal)
                for p in cuentas.filter(groups__name=rol).values_list('persona_id', flat=True)]

    def cruces(self, capilla_id, sacerdote_id, inicio, fin, excluir_id, mismo_grupo=None):
        mismo = Q(capilla_id=capilla_id)
        if sacerdote_id:
            mismo |= Q(sacerdote_id=sacerdote_id)
        qs = ocupan(EventoLiturgicoModel.objects.select_related('capilla')
                    .filter(mismo, fecha_hora_inicio__lt=fin, fecha_hora_fin__gt=inicio)
                    .exclude(estado='CANCELADO'))
        if excluir_id:
            qs = qs.exclude(pk=excluir_id)
        if mismo_grupo:
            qs = qs.exclude(tipo_evento_capilla_id=mismo_grupo[0], fecha_hora_inicio=mismo_grupo[1])
        return [f"{e.titulo} ({e.capilla.nombre}, {timezone.localtime(e.fecha_hora_inicio):%d/%m %H:%M})" for e in qs[:3]]

    def restricciones(self, capilla_id, inicio, fin):
        filas = list(HorarioAtencionModel.objects.filter(capilla_id=capilla_id, estado='ACTIVO'))
        franjas = {'ATENCION': [], 'DESCANSO': [], 'OCASIONAL': []}
        for dia in _dias(inicio, fin):
            for f in filas:
                if f.dia_semana == dia.weekday():
                    franjas[f.clase].append((_local(dia, f.hora_inicio), _local(dia, f.hora_fin)))
        bloqueos = (BloqueoCalendarioModel.objects.filter(estado='ACTIVO', inicio__lt=fin, fin__gt=inicio)
                    .filter(Q(capilla_id=capilla_id) | Q(capilla__isnull=True)).order_by('inicio'))
        return {
            'configurado': any(f.clase == 'ATENCION' for f in filas),
            'atencion': sorted(franjas['ATENCION']), 'descansos': sorted(franjas['DESCANSO']),
            'ocasional': sorted(franjas['OCASIONAL']),
            'bloqueos': [{'id': str(b.id), 'inicio': b.inicio, 'fin': b.fin, 'motivo': b.motivo,
                          'descripcion': b.descripcion, 'toda_la_parroquia': b.capilla_id is None} for b in bloqueos],
        }

    def eventos_en_rango(self, capilla_id, inicio, fin):
        qs = (EventoLiturgicoModel.objects.select_related('capilla', 'tipo_evento_capilla__tipo_evento')
              .filter(fecha_hora_inicio__lt=fin, fecha_hora_fin__gt=inicio).exclude(estado='CANCELADO')
              .order_by('fecha_hora_inicio'))
        if capilla_id:
            qs = qs.filter(capilla_id=capilla_id)
        return [{'id': str(e.id), 'titulo': e.titulo, 'tipo': e.tipo_evento_capilla.tipo_evento.nombre,
                 'capilla': e.capilla.nombre, 'fecha': f"{timezone.localtime(e.fecha_hora_inicio):%d/%m/%Y}",
                 'hora': f"{timezone.localtime(e.fecha_hora_inicio):%H:%M}"} for e in qs]

    def ocupados_exclusivos(self, capilla_id, inicio, fin):
        qs = ocupan(EventoLiturgicoModel.objects.filter(capilla_id=capilla_id, fecha_hora_inicio__lt=fin, fecha_hora_fin__gt=inicio)
                    .exclude(estado='CANCELADO').exclude(tipo_evento_capilla__tipo_evento__admite_varias_intenciones=True))
        return [(e.fecha_hora_inicio, e.fecha_hora_fin) for e in qs]

    def misas_fijas(self, capilla_id, inicio, fin):
        filas = list(HorarioMisaModel.objects.select_related('tipo_evento_capilla__tipo_evento')
                     .filter(capilla_id=capilla_id, estado='ACTIVO', tipo_evento_capilla__estado='ACTIVO'))
        misas = []
        for dia in _dias(inicio, fin):
            for h in filas:
                vigente = h.vigente_desde <= dia and (h.vigente_hasta is None or dia <= h.vigente_hasta)
                if h.dia_semana != dia.weekday() or not vigente:
                    continue
                oferta = h.tipo_evento_capilla
                ini = _local(dia, h.hora)
                fin_misa = ini + timedelta(minutes=oferta.duracion_efectiva)
                if ini < fin and fin_misa > inicio:
                    misas.append({
                        'horario_misa': str(h.id), 'inicio': ini, 'fin': fin_misa, 'tipo_evento_capilla': str(oferta.id),
                        'tipo_codigo': oferta.tipo_evento.codigo, 'tipo_nombre': oferta.tipo_evento.nombre,
                        'precio': str(h.precio_intencion if h.precio_intencion is not None else oferta.precio),
                        'admite_varias_intenciones': oferta.tipo_evento.admite_varias_intenciones,
                    })
        return sorted(misas, key=lambda m: m['inicio'])

    def guardar(self, datos, usuario, evento_id=None):
        valores = {c: datos.get(c) for c in CAMPOS}
        valores.update(fecha_hora_inicio=datos['inicio'], fecha_hora_fin=datos['fin'])
        valores['observaciones'] = valores['observaciones'] or ''
        if evento_id:
            EventoLiturgicoModel.objects.filter(pk=evento_id).update(**valores)
            return str(evento_id)
        return str(EventoLiturgicoModel.objects.create(registrado_por=usuario, **valores).pk)


def ofrecer_tipos(tipos, capillas):
    """
    Crea la oferta (TipoEventoCapilla) de cada tipo en cada capilla con el precio base del tipo.
    Las capillas importadas de Access (legacy_source: parroquias externas) la reciben INACTIVA.
    Las que ya existen no se tocan (conservan precio y estado).
    """
    TipoEventoCapillaModel.objects.bulk_create(
        [TipoEventoCapillaModel(capilla=c, tipo_evento=t, precio=t.precio_base,
                                estado='INACTIVO' if c.legacy_source else 'ACTIVO')
         for t in tipos for c in capillas],
        ignore_conflicts=True)


def ofrecer_tipos_comunes(capilla):
    """Al crear una capilla: se le ofrecen los tipos comunes activos."""
    ofrecer_tipos(TipoEventoModel.objects.filter(es_comun=True, estado='ACTIVO'), [capilla])


def codigo_libre(nombre):
    """Código para un tipo creado desde una capilla: MISA DE ASPIRANTES -> MISA_DE_ASPIRANTES (o _2, _3... si ya existe)."""
    base = slugify(nombre).replace('-', '_').upper()[:36] or 'TIPO'
    usados = set(TipoEventoModel.objects.filter(codigo__startswith=base).values_list('codigo', flat=True))
    codigo, n = base, 2
    while codigo in usados:
        codigo, n = f'{base}_{n}', n + 1
    return codigo


def _dias(inicio, fin):
    """Fechas locales que toca el rango [inicio, fin)."""
    d, ultimo = timezone.localtime(inicio).date(), timezone.localtime(fin - timedelta(microseconds=1)).date()
    while d <= ultimo:
        yield d
        d += timedelta(days=1)


def _local(dia, hora):
    return timezone.make_aware(datetime.combine(dia, hora))


class DjangoReservaRepository(ReservaRepositoryPort):
    def evento(self, evento_id):
        e = (EventoLiturgicoModel.objects.select_related('tipo_evento_capilla__tipo_evento')
             .filter(pk=evento_id).first())
        if not e:
            return None
        return {'id': str(e.id), 'capilla_id': str(e.capilla_id), 'tipo_evento_capilla_id': str(e.tipo_evento_capilla_id),
                'inicio': e.fecha_hora_inicio, 'fin': e.fecha_hora_fin, 'estado': e.estado,
                'admite_varias': e.tipo_evento_capilla.tipo_evento.admite_varias_intenciones}

    def buscar_evento(self, capilla_id, tipo_evento_capilla_id, inicio):
        e = (EventoLiturgicoModel.objects.filter(capilla_id=capilla_id, tipo_evento_capilla_id=tipo_evento_capilla_id,
                                                 fecha_hora_inicio=inicio, estado='PROGRAMADO').order_by('created_at').first())
        return str(e.id) if e else None

    def precio_unitario(self, evento_id):
        e = EventoLiturgicoModel.objects.select_related('tipo_evento_capilla').get(pk=evento_id)
        local = timezone.localtime(e.fecha_hora_inicio)
        especial = (HorarioMisaModel.objects
                    .filter(capilla_id=e.capilla_id, tipo_evento_capilla_id=e.tipo_evento_capilla_id, estado='ACTIVO',
                            dia_semana=local.weekday(), hora=local.time().replace(second=0, microsecond=0),
                            vigente_desde__lte=local.date(), precio_intencion__isnull=False)
                    .filter(Q(vigente_hasta__isnull=True) | Q(vigente_hasta__gte=local.date())).first())
        return especial.precio_intencion if especial else e.tipo_evento_capilla.precio

    def crear(self, datos, usuario):
        campos = ('evento_id', 'tipo_evento_capilla_id', 'solicitante_nombre', 'solicitante_telefono', 'usuario_id',
                  'persona_id', 'intencion', 'cantidad', 'monto_total', 'estado', 'origen', 'creo_evento', 'observaciones')
        valores = {c: datos.get(c) for c in campos}
        for c in ('solicitante_telefono', 'intencion', 'observaciones'):
            valores[c] = valores[c] or ''
        valores['origen'] = valores['origen'] or 'PRESENCIAL'
        return str(ReservaEventoModel.objects.create(registrado_por=usuario, **valores).pk)

    def reserva(self, reserva_id, bloquear=False):
        qs = ReservaEventoModel.objects.filter(pk=reserva_id)
        if bloquear:
            qs = qs.select_for_update()
        r = qs.first()
        if not r:
            return None
        e = EventoLiturgicoModel.objects.select_related('tipo_evento_capilla__tipo_evento').get(pk=r.evento_id)
        pagado = r.pagos.filter(estado='VALIDO').aggregate(t=Sum('monto'))['t'] or Decimal('0')
        return {'id': str(r.id), 'evento_id': str(r.evento_id), 'capilla_id': str(e.capilla_id), 'estado': r.estado,
                'monto_total': r.monto_total, 'pagado': pagado, 'creo_evento': r.creo_evento, 'usuario_id': r.usuario_id,
                'admite_varias': e.tipo_evento_capilla.tipo_evento.admite_varias_intenciones}

    def otro_pagado_en_horario(self, reserva_id):
        e = ReservaEventoModel.objects.select_related('evento').get(pk=reserva_id).evento
        return ocupan(EventoLiturgicoModel.objects
                      .filter(capilla_id=e.capilla_id, fecha_hora_inicio__lt=e.fecha_hora_fin, fecha_hora_fin__gt=e.fecha_hora_inicio)
                      .exclude(estado='CANCELADO').exclude(pk=e.pk)).exists()

    def registrar_pago(self, reserva_id, datos, usuario):
        return str(PagoReservaModel.objects.create(
            reserva_id=reserva_id, monto=datos['monto'], fecha=datos.get('fecha') or timezone.localdate(),
            metodo=datos['metodo'], nro_recibo=datos.get('nro_recibo') or '', registrado_por=usuario).pk)

    def pago(self, pago_id, bloquear=False):
        qs = PagoReservaModel.objects.filter(pk=pago_id)
        if bloquear:
            qs = qs.select_for_update()
        p = qs.first()
        if not p:
            return None
        capilla_id = EventoLiturgicoModel.objects.filter(reservas__pk=p.reserva_id).values_list('capilla_id', flat=True).first()
        return {'id': str(p.id), 'reserva_id': str(p.reserva_id), 'capilla_id': str(capilla_id), 'estado': p.estado, 'monto': p.monto}

    def anular_pago(self, pago_id, motivo, usuario):
        PagoReservaModel.objects.filter(pk=pago_id).update(estado='ANULADO', motivo_anulacion=motivo[:200], anulado_por=usuario,
                                                           updated_at=timezone.now())

    def cambiar_estado(self, reserva_id, estado):
        ReservaEventoModel.objects.filter(pk=reserva_id).update(estado=estado, updated_at=timezone.now())

    def reservas_vivas_del_evento(self, evento_id, excluir_id):
        return ReservaEventoModel.objects.filter(evento_id=evento_id).exclude(estado='CANCELADA').exclude(pk=excluir_id).count()

    def cancelar_evento(self, evento_id, motivo):
        e = EventoLiturgicoModel.objects.get(pk=evento_id)
        e.estado = 'CANCELADO'
        e.observaciones = f"{e.observaciones}\nCANCELADO: {motivo}".strip()
        e.save(update_fields=['estado', 'observaciones', 'updated_at'])


class NotificadorContableNulo(NotificadorContablePort):
    """Fase 3: no hace nada. La fase de contabilidad registrará aquí el ingreso de la reserva pagada."""

    def reserva_pagada(self, reserva_id):
        pass

    def reserva_deja_de_estar_pagada(self, reserva_id):
        pass


def _clero(capilla) -> int:
    return capilla.usuarios_asignados.filter(is_active=True, groups__name__in=ROLES_CLERO).distinct().count()


def faltantes_de(capilla) -> list:
    """Qué le falta a la capilla para aparecer en el calendario público ([] = se publica)."""
    if capilla.legacy_source:
        return faltantes_calendario({'legacy_source': capilla.legacy_source})
    datos = {c: getattr(capilla, c) for c in ('estado', 'legacy_source', 'whatsapp', 'telefono', 'direccion', 'coordenadas_gps')}
    return faltantes_calendario({**datos, 'clero': _clero(capilla)})


def capillas_publicas():
    """Capillas completas (criterio único: domain/publico.py). Pocas: las propias y activas."""
    from apps.sacramentos.adapters.secondary.fotos import precargar_fotos
    from apps.sacramentos.models import CapillaModel
    candidatas = (CapillaModel.objects.filter(estado='ACTIVA').filter(Q(legacy_source__isnull=True) | Q(legacy_source=''))
                  .select_related('parroquia').prefetch_related(precargar_fotos())
                  .order_by('nombre'))
    return [c for c in candidatas if not faltantes_de(c)]
