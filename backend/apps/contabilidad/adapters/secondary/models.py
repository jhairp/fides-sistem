from django.conf import settings
from django.db import models

from apps.common.models import BaseModel
from apps.contabilidad.domain.contabilidad import (
    ESTADOS_CIERRE, ESTADOS_CUENTA, ESTADOS_MOVIMIENTO, GRUPOS_CUENTA, ORIGENES_MOVIMIENTO, TIPOS_CUENTA,
)


def _opciones(valores):
    return [(v, v.replace('_', ' ').title()) for v in valores]


class CuentaContableModel(BaseModel):
    """Plan de cuentas (libro diario del Santuario). Sin borrado físico: INACTIVA."""
    codigo = models.CharField(max_length=20, unique=True, help_text='Ej. 1.1.1')
    nombre = models.CharField(max_length=120)
    tipo = models.CharField(max_length=10, choices=_opciones(TIPOS_CUENTA))
    grupo = models.CharField(max_length=30, choices=_opciones(GRUPOS_CUENTA))
    estado = models.CharField(max_length=20, choices=_opciones(ESTADOS_CUENTA), default='ACTIVA')

    class Meta:
        db_table = 'cuentas_contables'
        verbose_name = 'Cuenta Contable'
        verbose_name_plural = 'Cuentas Contables'
        ordering = ['codigo']

    def __str__(self):
        return f'{self.codigo} {self.nombre}'


class MovimientoContableModel(BaseModel):
    """Ingreso o egreso de una capilla. Sin borrado físico: ANULADO con motivo."""
    capilla = models.ForeignKey('sacramentos.CapillaModel', on_delete=models.RESTRICT, related_name='movimientos_contables')
    cuenta = models.ForeignKey(CuentaContableModel, on_delete=models.RESTRICT, related_name='movimientos')
    tipo = models.CharField(max_length=10, choices=_opciones(TIPOS_CUENTA), help_text='Derivado de la cuenta')
    fecha = models.DateField()
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    detalle = models.CharField(max_length=200, blank=True, default='')
    glosa = models.CharField(max_length=300, blank=True, default='')
    nro_comprobante = models.CharField(max_length=100, blank=True, default='')
    origen = models.CharField(max_length=12, choices=_opciones(ORIGENES_MOVIMIENTO), default='MANUAL')
    reserva = models.ForeignKey('liturgia.ReservaEventoModel', on_delete=models.RESTRICT, null=True, blank=True,
                                related_name='movimientos_contables')
    impresion_certificado = models.ForeignKey('sacramentos.ImpresionCertificadoModel', on_delete=models.RESTRICT, null=True,
                                              blank=True, related_name='movimientos_contables',
                                              help_text='Certificado impreso que generó este ingreso')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='movimientos_registrados')
    estado = models.CharField(max_length=10, choices=_opciones(ESTADOS_MOVIMIENTO), default='VALIDO')
    motivo_anulacion = models.CharField(max_length=200, blank=True, default='')
    anulado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='movimientos_anulados')
    legacy_source = models.CharField(max_length=40, blank=True, default='', db_default='', help_text='Origen de una importación, ej. LIBRO_DIARIO_2026')
    legacy_ref = models.CharField(max_length=60, blank=True, default='', db_default='', help_text='Referencia en el origen, ej. ENERO 2026!14')

    class Meta:
        db_table = 'movimientos_contables'
        verbose_name = 'Movimiento Contable'
        verbose_name_plural = 'Movimientos Contables'
        ordering = ['fecha', 'created_at']
        constraints = [
            models.CheckConstraint(condition=models.Q(monto__gt=0), name='ck_movimiento_monto_positivo'),
            # Un solo ingreso válido por reserva (los anulados quedan como historial)
            models.UniqueConstraint(fields=['reserva'], condition=models.Q(estado='VALIDO'), name='uq_ingreso_valido_por_reserva'),
            models.UniqueConstraint(fields=['impresion_certificado'], condition=models.Q(estado='VALIDO'),
                                    name='uq_ingreso_valido_por_certificado'),
            models.UniqueConstraint(fields=['legacy_source', 'legacy_ref'], condition=~models.Q(legacy_source=''), name='uq_movimiento_legacy'),
        ]
        indexes = [models.Index(fields=['capilla', 'fecha'], name='idx_movimientos_capilla_fecha')]

    def __str__(self):
        return f'{self.tipo} · {self.monto} Bs · {self.detalle or self.cuenta}'


class CierreMensualModel(BaseModel):
    """Cierre de un mes de una capilla: congela totales y saldos. Solo administración lo reabre (REABIERTO)."""
    capilla = models.ForeignKey('sacramentos.CapillaModel', on_delete=models.RESTRICT, related_name='cierres_mensuales')
    anio = models.PositiveSmallIntegerField()
    mes = models.PositiveSmallIntegerField()
    total_ingresos = models.DecimalField(max_digits=12, decimal_places=2)
    total_egresos = models.DecimalField(max_digits=12, decimal_places=2)
    saldo_anterior = models.DecimalField(max_digits=12, decimal_places=2)
    saldo_final = models.DecimalField(max_digits=12, decimal_places=2)
    estado = models.CharField(max_length=10, choices=_opciones(ESTADOS_CIERRE), default='CERRADO')
    cerrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='cierres_realizados')
    fecha = models.DateTimeField(help_text='Último cierre o reapertura')

    class Meta:
        db_table = 'cierres_mensuales'
        verbose_name = 'Cierre Mensual'
        verbose_name_plural = 'Cierres Mensuales'
        ordering = ['-anio', '-mes']
        constraints = [
            models.UniqueConstraint(fields=['capilla', 'anio', 'mes'], name='uq_cierre_capilla_mes'),
            models.CheckConstraint(condition=models.Q(mes__gte=1, mes__lte=12), name='ck_cierre_mes'),
        ]

    def __str__(self):
        return f'{self.mes:02d}/{self.anio}'
