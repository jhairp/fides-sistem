from django.conf import settings
from django.db import models

from apps.common.models import BaseModel
from apps.liturgia.domain.evento import ESTADOS, TIPOS


class EventoLiturgicoModel(BaseModel):
    """Misa, intención o celebración agendada en una capilla. Sin borrado físico: se cancela."""
    capilla = models.ForeignKey('sacramentos.CapillaModel', on_delete=models.RESTRICT, related_name='eventos')
    tipo = models.CharField(max_length=30, choices=[(t, t.replace('_', ' ').title()) for t in TIPOS])
    titulo = models.CharField(max_length=150)
    intencion = models.TextField(blank=True, default='', help_text='Intención de la misa (no se muestra a feligreses)')
    solicitante = models.CharField(max_length=150, blank=True, default='')
    fecha_hora_inicio = models.DateTimeField()
    duracion_minutos = models.PositiveIntegerField(default=60)
    fecha_hora_fin = models.DateTimeField(help_text='Calculado: inicio + duración')
    sacerdote = models.ForeignKey('sacramentos.PersonaModel', on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='eventos_celebrados')
    estado = models.CharField(max_length=20, default='PROGRAMADO', choices=[(e, e.title()) for e in ESTADOS])
    observaciones = models.TextField(blank=True, default='')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name='eventos_registrados')

    class Meta:
        db_table = 'eventos_liturgicos'
        verbose_name = 'Evento Litúrgico'
        verbose_name_plural = 'Eventos Litúrgicos'
        ordering = ['fecha_hora_inicio']
        indexes = [models.Index(fields=['capilla', 'fecha_hora_inicio'], name='idx_eventos_capilla_inicio')]
