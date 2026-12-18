from django.conf import settings
from django.db import models

from apps.common.models import BaseModel
from apps.liturgia.domain.evento import CATEGORIAS_TIPO, ESTADOS, ESTADOS_TIPO

_ESTADOS_TIPO = [(e, e.title()) for e in ESTADOS_TIPO]


class TipoEventoModel(BaseModel):
    """Catálogo general de tipos de evento (misa de difunto, bautismo...). Sin borrado físico: INACTIVO."""
    codigo = models.CharField(max_length=40, unique=True, help_text='Identificador estable, ej. MISA_DIFUNTO')
    nombre = models.CharField(max_length=120)
    categoria = models.CharField(max_length=20, choices=[(c, c.title()) for c in CATEGORIAS_TIPO], default='MISA')
    es_comun = models.BooleanField(default=True, help_text='Común: se ofrece en todas las capillas. Específico: solo donde se habilite')
    duracion_minutos = models.PositiveIntegerField(default=60)
    admite_varias_intenciones = models.BooleanField(default=False, help_text='Varias intenciones en el mismo horario (sin cupo máximo)')
    precio_base = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                      help_text='Precio en Bs con que se ofrece al habilitarlo en una capilla')
    # La FK a cuentas contables llega con el módulo de contabilidad
    cuenta_contable_codigo = models.CharField(max_length=20, blank=True, default='')
    estado = models.CharField(max_length=20, choices=_ESTADOS_TIPO, default='ACTIVO')

    class Meta:
        db_table = 'tipos_evento'
        verbose_name = 'Tipo de Evento'
        verbose_name_plural = 'Tipos de Evento'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class TipoEventoCapillaModel(BaseModel):
    """Tipo de evento que ofrece una capilla, con su precio en Bs. Sin borrado físico: INACTIVO."""
    capilla = models.ForeignKey('sacramentos.CapillaModel', on_delete=models.RESTRICT, related_name='tipos_evento')
    tipo_evento = models.ForeignKey(TipoEventoModel, on_delete=models.RESTRICT, related_name='capillas')
    precio = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text='Bs')
    duracion_minutos = models.PositiveIntegerField(null=True, blank=True, help_text='Vacío = la del tipo')
    estado = models.CharField(max_length=20, choices=_ESTADOS_TIPO, default='ACTIVO')

    class Meta:
        db_table = 'tipos_evento_capilla'
        verbose_name = 'Tipo de Evento por Capilla'
        verbose_name_plural = 'Tipos de Evento por Capilla'
        ordering = ['tipo_evento__nombre']
        constraints = [models.UniqueConstraint(fields=['capilla', 'tipo_evento'], name='uq_tipo_evento_capilla')]

    @property
    def duracion_efectiva(self):
        return self.duracion_minutos or self.tipo_evento.duracion_minutos


class EventoLiturgicoModel(BaseModel):
    """Misa, intención o celebración agendada en una capilla. Sin borrado físico: se cancela."""
    capilla = models.ForeignKey('sacramentos.CapillaModel', on_delete=models.RESTRICT, related_name='eventos')
    tipo_evento_capilla = models.ForeignKey(TipoEventoCapillaModel, on_delete=models.RESTRICT, related_name='eventos')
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
