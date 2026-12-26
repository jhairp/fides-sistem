from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import BaseModel
from apps.liturgia.domain.evento import CATEGORIAS_TIPO, ESTADOS, ESTADOS_TIPO
from apps.liturgia.domain.intercambios import ESTADOS_INTERCAMBIO
from apps.liturgia.domain.horarios import CLASES_HORARIO, ESTADOS_BLOQUEO, MOTIVOS_BLOQUEO
from apps.liturgia.domain.reservas import ESTADOS_PAGO, ESTADOS_RESERVA, METODOS_PAGO, ORIGENES

_ESTADOS_TIPO = [(e, e.title()) for e in ESTADOS_TIPO]


def _fecha_hora(momento):
    return f'{timezone.localtime(momento):%d/%m/%Y %H:%M}'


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
    cuenta_contable = models.ForeignKey('contabilidad.CuentaContableModel', on_delete=models.SET_NULL, null=True, blank=True,
                                        related_name='tipos_evento', help_text='Cuenta de ingreso; vacía = 1.1.14 Donación')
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

    def __str__(self):
        return self.tipo_evento.nombre

    @property
    def duracion_efectiva(self):
        return self.duracion_minutos or self.tipo_evento.duracion_minutos

    def tipo_compartido(self):
        return TipoEventoCapillaModel.objects.filter(tipo_evento_id=self.tipo_evento_id).exclude(pk=self.pk).exists()


class EventoLiturgicoModel(BaseModel):
    """Misa o celebración agendada en una capilla; las intenciones y solicitudes son reservas. Sin borrado físico: se cancela."""
    capilla = models.ForeignKey('sacramentos.CapillaModel', on_delete=models.RESTRICT, related_name='eventos')
    tipo_evento_capilla = models.ForeignKey(TipoEventoCapillaModel, on_delete=models.RESTRICT, related_name='eventos')
    titulo = models.CharField(max_length=150)
    fecha_hora_inicio = models.DateTimeField()
    duracion_minutos = models.PositiveIntegerField(default=60)
    fecha_hora_fin = models.DateTimeField(help_text='Calculado: inicio + duración')
    sacerdote = models.ForeignKey('sacramentos.PersonaModel', on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='eventos_celebrados')
    estado = models.CharField(max_length=20, default='PROGRAMADO', choices=[(e, e.title()) for e in ESTADOS])
    observaciones = models.TextField(blank=True, default='')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name='eventos_registrados')
    legacy_source = models.CharField(max_length=40, blank=True, default='', db_default='', help_text='Origen de una importación, ej. LIBRO_DIARIO_2026')
    legacy_ref = models.CharField(max_length=60, blank=True, default='', db_default='', help_text='Referencia en el origen, ej. ENERO 2026!14')

    class Meta:
        db_table = 'eventos_liturgicos'
        verbose_name = 'Evento Litúrgico'
        verbose_name_plural = 'Eventos Litúrgicos'
        ordering = ['fecha_hora_inicio']
        indexes = [models.Index(fields=['capilla', 'fecha_hora_inicio'], name='idx_eventos_capilla_inicio')]
        constraints = [
            models.UniqueConstraint(fields=['legacy_source', 'legacy_ref'], condition=~models.Q(legacy_source=''), name='uq_evento_legacy'),
        ]

    def __str__(self):
        return f'{self.titulo} · {_fecha_hora(self.fecha_hora_inicio)}'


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

    def __str__(self):
        return f'{self.get_dia_semana_display()} {self.hora_inicio:%H:%M} a {self.hora_fin:%H:%M} · {self.clase}'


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

    def __str__(self):
        return f'{self.get_dia_semana_display()} {self.hora:%H:%M} · {self.tipo_evento_capilla}'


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

    def __str__(self):
        return f'{self.descripcion or self.motivo} · {_fecha_hora(self.inicio)}'


class IntercambioEventoModel(BaseModel):
    """Pedido de un sacerdote a otro para que celebre un evento suyo; el otro confirma. Sin borrado físico: RETIRADO."""
    evento = models.ForeignKey(EventoLiturgicoModel, on_delete=models.RESTRICT, related_name='intercambios')
    solicitante = models.ForeignKey('sacramentos.PersonaModel', on_delete=models.RESTRICT, related_name='intercambios_pedidos')
    destino = models.ForeignKey('sacramentos.PersonaModel', on_delete=models.RESTRICT, related_name='intercambios_recibidos')
    mensaje = models.CharField(max_length=300, blank=True, default='')
    estado = models.CharField(max_length=20, choices=[(e, e.title()) for e in ESTADOS_INTERCAMBIO], default='PENDIENTE')
    visto = models.BooleanField(default=False, help_text='El solicitante ya vio la respuesta')

    class Meta:
        db_table = 'intercambios_evento'
        verbose_name = 'Intercambio de Evento'
        verbose_name_plural = 'Intercambios de Evento'
        ordering = ['created_at']
        constraints = [models.UniqueConstraint(fields=['evento'], condition=models.Q(estado='PENDIENTE'),
                                               name='uq_intercambio_pendiente')]

    def __str__(self):
        return f'{self.evento} · de {self.solicitante} a {self.destino}'


class EventoVistoModel(BaseModel):
    """El sacerdote ya vio el aviso de este evento. Va por sacerdote: si lo reasignan, el nuevo también recibe el aviso."""
    evento = models.ForeignKey(EventoLiturgicoModel, on_delete=models.RESTRICT, related_name='vistos')
    sacerdote = models.ForeignKey('sacramentos.PersonaModel', on_delete=models.RESTRICT, related_name='eventos_vistos')

    class Meta:
        db_table = 'eventos_vistos'
        verbose_name = 'Evento Visto'
        verbose_name_plural = 'Eventos Vistos'
        constraints = [models.UniqueConstraint(fields=['evento', 'sacerdote'], name='uq_evento_visto')]


class ReservaEventoModel(BaseModel):
    """
    Intención o solicitud sobre un evento (una misa admite varias). El monto se congela al crear.
    Una solicitud sin pago no aparta el espacio. Sin borrado físico: CANCELADA.
    """
    evento = models.ForeignKey(EventoLiturgicoModel, on_delete=models.RESTRICT, related_name='reservas')
    tipo_evento_capilla = models.ForeignKey(TipoEventoCapillaModel, on_delete=models.RESTRICT, related_name='reservas')
    solicitante_nombre = models.CharField(max_length=150)
    solicitante_telefono = models.CharField(max_length=20, blank=True, default='')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='reservas_evento', help_text='Feligrés que la solicitó por la web')
    persona = models.ForeignKey('sacramentos.PersonaModel', on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='reservas_evento')
    intencion = models.TextField(blank=True, default='', help_text='Privada: no se muestra a otros feligreses')
    cantidad = models.PositiveIntegerField(default=1, help_text='Ej. 2 bautizos en la misma celebración')
    monto_total = models.DecimalField(max_digits=10, decimal_places=2, help_text='Bs; precio × cantidad, congelado')
    estado = models.CharField(max_length=20, choices=[(e, e.title()) for e in ESTADOS_RESERVA], default='SOLICITADA')
    origen = models.CharField(max_length=20, choices=[(o, o.title()) for o in ORIGENES], default='PRESENCIAL')
    creo_evento = models.BooleanField(default=False, help_text='El evento se programó para esta solicitud')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='reservas_registradas')
    observaciones = models.TextField(blank=True, default='')
    legacy_source = models.CharField(max_length=40, blank=True, default='', db_default='', help_text='Origen de una importación, ej. LIBRO_DIARIO_2026')
    legacy_ref = models.CharField(max_length=60, blank=True, default='', db_default='', help_text='Referencia en el origen, ej. ENERO 2026!14')

    class Meta:
        db_table = 'reservas_evento'
        verbose_name = 'Reserva de Evento'
        verbose_name_plural = 'Reservas de Evento'
        ordering = ['created_at']
        indexes = [models.Index(fields=['estado'], name='idx_reservas_estado')]
        constraints = [
            models.CheckConstraint(condition=models.Q(cantidad__gte=1), name='ck_reserva_cantidad'),
            models.CheckConstraint(condition=models.Q(monto_total__gte=0), name='ck_reserva_monto'),
            models.UniqueConstraint(fields=['legacy_source', 'legacy_ref'], condition=~models.Q(legacy_source=''), name='uq_reserva_legacy'),
        ]

    def __str__(self):
        return f'{self.solicitante_nombre} · {self.evento}'


class PagoReservaModel(BaseModel):
    """Pago (total o anticipo) de una reserva, en QR o efectivo. Sin borrado físico: ANULADO con motivo."""
    reserva = models.ForeignKey(ReservaEventoModel, on_delete=models.RESTRICT, related_name='pagos')
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    fecha = models.DateField()
    metodo = models.CharField(max_length=10, choices=[(m, m.title()) for m in METODOS_PAGO])
    nro_recibo = models.CharField(max_length=50, blank=True, default='')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='pagos_registrados')
    estado = models.CharField(max_length=10, choices=[(e, e.title()) for e in ESTADOS_PAGO], default='VALIDO')
    motivo_anulacion = models.CharField(max_length=200, blank=True, default='')
    anulado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='pagos_anulados')
    legacy_source = models.CharField(max_length=40, blank=True, default='', db_default='', help_text='Origen de una importación, ej. LIBRO_DIARIO_2026')
    legacy_ref = models.CharField(max_length=60, blank=True, default='', db_default='', help_text='Referencia en el origen, ej. ENERO 2026!14')

    class Meta:
        db_table = 'pagos_reserva'
        verbose_name = 'Pago de Reserva'
        verbose_name_plural = 'Pagos de Reserva'
        ordering = ['fecha', 'created_at']
        constraints = [
            models.CheckConstraint(condition=models.Q(monto__gt=0), name='ck_pago_monto_positivo'),
            models.UniqueConstraint(fields=['legacy_source', 'legacy_ref'], condition=~models.Q(legacy_source=''), name='uq_pago_legacy'),
        ]

    def __str__(self):
        return f'{self.monto} Bs · {self.reserva}'
