from django.db.models import Q
from django.utils import timezone

from apps.liturgia.ports.evento_repository_port import EventoRepositoryPort
from .models import EventoLiturgicoModel

CAMPOS = ('capilla_id', 'tipo', 'titulo', 'intencion', 'solicitante', 'duracion_minutos',
          'sacerdote_id', 'estado', 'observaciones')


class DjangoEventoRepository(EventoRepositoryPort):
    def obtener(self, evento_id):
        e = EventoLiturgicoModel.objects.filter(pk=evento_id).first()
        if not e:
            return None
        datos = {c: getattr(e, c) for c in CAMPOS}
        datos['capilla_id'] = str(e.capilla_id)
        datos['sacerdote_id'] = str(e.sacerdote_id) if e.sacerdote_id else None
        datos['inicio'] = e.fecha_hora_inicio
        datos['fin'] = e.fecha_hora_fin
        return datos

    def cruces(self, capilla_id, sacerdote_id, inicio, fin, excluir_id):
        mismo = Q(capilla_id=capilla_id)
        if sacerdote_id:
            mismo |= Q(sacerdote_id=sacerdote_id)
        qs = (EventoLiturgicoModel.objects.select_related('capilla')
              .filter(mismo, fecha_hora_inicio__lt=fin, fecha_hora_fin__gt=inicio)
              .exclude(estado='CANCELADO'))
        if excluir_id:
            qs = qs.exclude(pk=excluir_id)
        return [f"{e.titulo} ({e.capilla.nombre}, {timezone.localtime(e.fecha_hora_inicio):%d/%m %H:%M})" for e in qs[:3]]

    def guardar(self, datos, usuario, evento_id=None):
        valores = {c: datos.get(c) for c in CAMPOS}
        valores.update(fecha_hora_inicio=datos['inicio'], fecha_hora_fin=datos['fin'])
        for c in ('intencion', 'solicitante', 'observaciones'):
            valores[c] = valores[c] or ''
        if evento_id:
            EventoLiturgicoModel.objects.filter(pk=evento_id).update(**valores)
            return str(evento_id)
        return str(EventoLiturgicoModel.objects.create(registrado_por=usuario, **valores).pk)
