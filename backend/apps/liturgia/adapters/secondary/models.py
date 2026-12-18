from django.conf import settings
from django.db import models

from apps.common.models import BaseModel
from apps.liturgia.domain.evento import CATEGORIAS_TIPO, ESTADOS, ESTADOS_TIPO
from apps.liturgia.domain.horarios import CLASES_HORARIO, ESTADOS_BLOQUEO, MOTIVOS_BLOQUEO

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


_DIAS = [(0, 'Lunes'), (1, 'Martes'), (2, 'Miércoles'), (3, 'Jueves'), (4, 'Viernes'), (5, 'Sábado'), (6, 'Domingo')]


class HorarioAtencionModel(BaseModel):
    """Franja semanal de atención (o de descanso/almuerzo) de una capilla. Sin borrado físico: INACTIVO."""
    capilla = models.ForeignKey('sacramentos.CapillaModel', on_delete=models.RESTRICT, related_name='horarios_atencion')
    dia_semana = models.PositiveSmallIntegerField(choices=_DIAS, help_text='0 = lunes … 6 = domingo')
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    clase = models.CharField(max_length=20, choices=[(c, c.title()) for c in CLASES_HORARIO], default='ATENCION')
    estado = models.CharField(max_length=20, choices=_ESTADOS_TIPO, default='ACTIVO')

    class Meta:
        db_table = 'horarios_atencion'
        verbose_name = 'Horario de Atención'
        verbose_name_plural = 'Horarios de Atención'
        ordering = ['capilla', 'dia_semana', 'hora_inicio']
        constraints = [models.CheckConstraint(condition=models.Q(hora_fin__gt=models.F('hora_inicio')),
                                              name='ck_horario_atencion_fin_mayor')]


class HorarioMisaModel(BaseModel):
    """Misa fija de la grilla semanal de una capilla. Sin borrado físico: INACTIVO."""
    capilla = models.ForeignKey('sacramentos.CapillaModel', on_delete=models.RESTRICT, related_name='horarios_misa')
    dia_semana = models.PositiveSmallIntegerField(choices=_DIAS)
    hora = models.TimeField()
    tipo_evento_capilla = models.ForeignKey(TipoEventoCapillaModel, on_delete=models.RESTRICT, related_name='horarios_misa')
    precio_intencion = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
                                           help_text='Bs; vacío = el precio del tipo en la capilla')
    vigente_desde = models.DateField()
    vigente_hasta = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=_ESTADOS_TIPO, default='ACTIVO')

    class Meta:
        db_table = 'horarios_misa'
        verbose_name = 'Horario de Misa'
        verbose_name_plural = 'Horarios de Misa'
        ordering = ['capilla', 'dia_semana', 'hora']


class BloqueoCalendarioModel(BaseModel):
    """Feriado, retiro o indisponibilidad. capilla vacía = toda la parroquia. Sin borrado físico: ANULADO."""
    capilla = models.ForeignKey('sacramentos.CapillaModel', on_delete=models.RESTRICT, null=True, blank=True,
                                related_name='bloqueos')
    inicio = models.DateTimeField()
    fin = models.DateTimeField()
    motivo = models.CharField(max_length=20, choices=[(m, m.title()) for m in MOTIVOS_BLOQUEO])
    descripcion = models.CharField(max_length=200, blank=True, default='')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='bloqueos_registrados', help_text='Vacío = precargado por el sistema')
    estado = models.CharField(max_length=20, choices=[(e, e.title()) for e in ESTADOS_BLOQUEO], default='ACTIVO')

    class Meta:
        db_table = 'bloqueos_calendario'
        verbose_name = 'Bloqueo de Calendario'
        verbose_name_plural = 'Bloqueos de Calendario'
        ordering = ['inicio']
        constraints = [models.CheckConstraint(condition=models.Q(fin__gt=models.F('inicio')), name='ck_bloqueo_fin_mayor')]
        indexes = [models.Index(fields=['inicio', 'fin'], name='idx_bloqueos_rango')]
