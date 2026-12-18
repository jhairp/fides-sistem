from datetime import datetime, timedelta

from django.db.models import Q
from django.utils import timezone

from apps.liturgia.ports.evento_repository_port import EventoRepositoryPort
from .models import (
    BloqueoCalendarioModel, EventoLiturgicoModel, HorarioAtencionModel, HorarioMisaModel, TipoEventoCapillaModel,
    TipoEventoModel,
)

CAMPOS = ('capilla_id', 'tipo_evento_capilla_id', 'titulo', 'intencion', 'solicitante', 'duracion_minutos',
          'sacerdote_id', 'estado', 'observaciones')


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
                'activo': f.estado == 'ACTIVO' and f.tipo_evento.estado == 'ACTIVO',
                'admite_varias': f.tipo_evento.admite_varias_intenciones}

    def cruces(self, capilla_id, sacerdote_id, inicio, fin, excluir_id, mismo_grupo=None):
        mismo = Q(capilla_id=capilla_id)
        if sacerdote_id:
            mismo |= Q(sacerdote_id=sacerdote_id)
        qs = (EventoLiturgicoModel.objects.select_related('capilla')
              .filter(mismo, fecha_hora_inicio__lt=fin, fecha_hora_fin__gt=inicio)
              .exclude(estado='CANCELADO'))
        if excluir_id:
            qs = qs.exclude(pk=excluir_id)
        if mismo_grupo:
            qs = qs.exclude(tipo_evento_capilla_id=mismo_grupo[0], fecha_hora_inicio=mismo_grupo[1])
        return [f"{e.titulo} ({e.capilla.nombre}, {timezone.localtime(e.fecha_hora_inicio):%d/%m %H:%M})" for e in qs[:3]]

    def restricciones(self, capilla_id, inicio, fin):
        filas = list(HorarioAtencionModel.objects.filter(capilla_id=capilla_id, estado='ACTIVO'))
        atencion, descansos = [], []
        for dia in _dias(inicio, fin):
            for f in filas:
                if f.dia_semana == dia.weekday():
                    (atencion if f.clase == 'ATENCION' else descansos).append(
                        (_local(dia, f.hora_inicio), _local(dia, f.hora_fin)))
        bloqueos = (BloqueoCalendarioModel.objects.filter(estado='ACTIVO', inicio__lt=fin, fin__gt=inicio)
                    .filter(Q(capilla_id=capilla_id) | Q(capilla__isnull=True)).order_by('inicio'))
        return {
            'configurado': any(f.clase == 'ATENCION' for f in filas),
            'atencion': sorted(atencion), 'descansos': sorted(descansos),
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
        qs = (EventoLiturgicoModel.objects.filter(capilla_id=capilla_id, fecha_hora_inicio__lt=fin, fecha_hora_fin__gt=inicio)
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
        for c in ('intencion', 'solicitante', 'observaciones'):
            valores[c] = valores[c] or ''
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


def _dias(inicio, fin):
    """Fechas locales que toca el rango [inicio, fin)."""
    d, ultimo = timezone.localtime(inicio).date(), timezone.localtime(fin - timedelta(microseconds=1)).date()
    while d <= ultimo:
        yield d
        d += timedelta(days=1)


def _local(dia, hora):
    return timezone.make_aware(datetime.combine(dia, hora))
