from datetime import date
from decimal import Decimal

from django.db.models import DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.contabilidad.adapters.secondary.models import CierreMensualModel, CuentaContableModel, MovimientoContableModel
from apps.contabilidad.application.use_cases import IngresoDeReservaUseCase
from apps.contabilidad.domain.contabilidad import ContabilidadError, cuentas_mensuales, orden_codigo, rango_mes
from apps.contabilidad.ports.repositorio import ContabilidadRepositoryPort
from apps.liturgia.domain.reservas import ReservaError
from apps.liturgia.ports.reserva_ports import NotificadorContablePort

CERO = Value(Decimal('0'), output_field=DecimalField(max_digits=12, decimal_places=2))


def suma(filtro: Q):
    return Coalesce(Sum('monto', filter=filtro), CERO)


def movimientos_validos(capilla_id=None, capillas=None):
    """Movimientos válidos de una capilla, o de un conjunto (None = todas)."""
    qs = MovimientoContableModel.objects.filter(estado='VALIDO')
    if capilla_id:
        return qs.filter(capilla_id=capilla_id)
    return qs if capillas is None else qs.filter(capilla_id__in=capillas)


class DjangoContabilidadRepository(ContabilidadRepositoryPort):
    def cuenta(self, cuenta_id=None, codigo=''):
        c = CuentaContableModel.objects.filter(**({'pk': cuenta_id} if cuenta_id else {'codigo': codigo})).first()
        return c and {'id': c.id, 'codigo': c.codigo, 'tipo': c.tipo, 'estado': c.estado}

    def mes_cerrado(self, capilla_id, fecha):
        return CierreMensualModel.objects.filter(capilla_id=capilla_id, anio=fecha.year, mes=fecha.month, estado='CERRADO').exists()

    def crear_movimiento(self, d):
        return MovimientoContableModel.objects.create(
            capilla_id=d['capilla_id'], cuenta_id=d['cuenta_id'], tipo=d['tipo'], fecha=d['fecha'], monto=d['monto'],
            detalle=d.get('detalle', ''), glosa=d.get('glosa', ''), nro_comprobante=d.get('nro_comprobante', ''),
            origen=d['origen'], reserva_id=d.get('reserva_id'), impresion_certificado_id=d.get('impresion_certificado_id'),
            registrado_por=d.get('registrado_por')).pk

    def movimiento(self, movimiento_id, bloquear=False):
        qs = MovimientoContableModel.objects.select_for_update() if bloquear else MovimientoContableModel.objects
        m = qs.filter(pk=movimiento_id).first()
        return m and {'id': m.id, 'capilla_id': m.capilla_id, 'fecha': m.fecha, 'estado': m.estado, 'origen': m.origen}

    def anular_movimiento(self, movimiento_id, motivo, usuario):
        MovimientoContableModel.objects.filter(pk=movimiento_id).update(
            estado='ANULADO', motivo_anulacion=motivo, anulado_por=usuario, updated_at=timezone.now())

    def ingreso_de_reserva(self, reserva_id):
        m = MovimientoContableModel.objects.filter(reserva_id=reserva_id, estado='VALIDO').first()
        return m and {'id': m.id, 'capilla_id': m.capilla_id, 'fecha': m.fecha}

    def datos_reserva(self, reserva_id):
        from apps.liturgia.models import ReservaEventoModel
        r = ReservaEventoModel.objects.select_related('evento', 'tipo_evento_capilla__tipo_evento').get(pk=reserva_id)
        validos = list(r.pagos.filter(estado='VALIDO').order_by('fecha', 'created_at'))
        anulado = r.pagos.filter(estado='ANULADO').order_by('updated_at').last()
        tipo = r.tipo_evento_capilla.tipo_evento
        detalle = f'{tipo.nombre} · {r.solicitante_nombre}'
        if r.cantidad > 1:
            detalle += f' ({r.cantidad})'
        return {
            'capilla_id': r.evento.capilla_id, 'monto_total': r.monto_total,
            'fecha': validos[-1].fecha if validos else timezone.localdate(),
            'cuenta_id': tipo.cuenta_contable_id, 'detalle': detalle[:200],
            'recibos': ', '.join(p.nro_recibo for p in validos if p.nro_recibo)[:100],
            'usuario': validos[-1].registrado_por if validos else None,
            'motivo_anulacion': anulado.motivo_anulacion if anulado else '',
            'usuario_anulacion': anulado.anulado_por if anulado else None,
        }

    def ingreso_de_impresion(self, impresion_id):
        m = MovimientoContableModel.objects.filter(impresion_certificado_id=impresion_id, estado='VALIDO').first()
        return m and {'id': m.id, 'capilla_id': m.capilla_id, 'fecha': m.fecha}

    def datos_impresion(self, impresion_id):
        from apps.sacramentos.models import ImpresionCertificadoModel, PrecioCertificadoModel
        i = ImpresionCertificadoModel.objects.select_related('partida__libro__capilla', 'usuario').get(pk=impresion_id)
        p = i.partida
        tipo = p.libro.tipo_sacramento
        precio = PrecioCertificadoModel.objects.filter(capilla_id=p.libro.capilla_id, tipo_sacramento=tipo).first()
        detalle = f'CERTIFICADO DE {NOMBRE_CERTIFICADO.get(tipo, tipo)} · {titulares_partida(p)}'
        return {
            'capilla_id': p.libro.capilla_id, 'monto': i.monto, 'fecha': timezone.localdate(i.created_at),
            'cuenta_id': precio.cuenta_contable_id if precio else None, 'detalle': detalle[:200],
            'glosa': f'HOJA Nº {i.numero_papel} · LIBRO {p.libro.numero_libro} FOLIO {p.numero_folio} PARTIDA {p.numero_partida}'[:300],
            'recibo': i.numero_recibo[:100], 'usuario': i.usuario,
        }

    def cierre(self, capilla_id, anio, mes, bloquear=False):
        qs = CierreMensualModel.objects.select_for_update() if bloquear else CierreMensualModel.objects
        c = qs.filter(capilla_id=capilla_id, anio=anio, mes=mes).first()
        return c and {'id': c.id, 'estado': c.estado}

    def totales(self, capilla_id, desde, hasta):
        t = movimientos_validos(capilla_id).filter(fecha__range=(desde, hasta)).aggregate(
            i=suma(Q(tipo='INGRESO')), e=suma(Q(tipo='EGRESO')))
        return t['i'], t['e']

    def saldo_antes(self, capilla_id, fecha: date):
        return saldo_antes(fecha, capilla_id)

    def guardar_cierre(self, d, cierre_id=None):
        campos = {k: v for k, v in d.items() if k not in ('usuario', 'capilla_id')}
        campos.update(cerrado_por=d['usuario'], fecha=timezone.now())
        if cierre_id:
            CierreMensualModel.objects.filter(pk=cierre_id).update(**campos)
            return cierre_id
        return CierreMensualModel.objects.create(capilla_id=d['capilla_id'], **campos).pk


NOMBRE_CERTIFICADO = {'BAUTISMO': 'BAUTISMO', 'MATRIMONIO': 'MATRIMONIO', 'COMUNION': 'PRIMERA COMUNIÓN',
                      'CONFIRMACION': 'CONFIRMACIÓN'}
# Titulares de cada partida (relación de detalle -> campos de la persona)
_TITULARES = {'BAUTISMO': ('bautismo', ('bautizado',)), 'MATRIMONIO': ('matrimonio', ('novio', 'novia')),
              'COMUNION': ('comunion', ('comulgante',)), 'CONFIRMACION': ('confirmacion', ('confirmado',))}


def titulares_partida(partida) -> str:
    """Nombre completo del titular (en matrimonio, "NOVIO Y NOVIA")."""
    relacion, campos = _TITULARES.get(partida.libro.tipo_sacramento, ('', ()))
    detalle = getattr(partida, relacion, None) if relacion else None
    nombres = []
    for campo in campos:
        persona = getattr(detalle, campo, None) if detalle else None
        if persona:
            nombres.append(' '.join(x for x in (persona.nombres, persona.apellido_paterno, persona.apellido_materno) if x))
    return ' Y '.join(nombres).upper() or 'SIN NOMBRE'


def saldo_antes(fecha: date, capilla_id=None, capillas=None) -> Decimal:
    """Saldo acumulado (ingresos - egresos válidos) antes de la fecha: el "saldo mes anterior" del libro."""
    t = movimientos_validos(capilla_id, capillas).filter(fecha__lt=fecha).aggregate(
        i=suma(Q(tipo='INGRESO')), e=suma(Q(tipo='EGRESO')))
    return t['i'] - t['e']


def informe_mensual(anio: int, mes: int, capilla_id=None, capillas=None) -> dict:
    """Cuentas mensuales del libro (saldo mes anterior, totales por cuenta, saldo). Lanza ContabilidadError si el mes no es válido."""
    inicio, fin = rango_mes(anio, mes)
    qs = movimientos_validos(capilla_id, capillas).filter(fecha__range=(inicio, fin))
    totales = dict(qs.values_list('cuenta_id').annotate(t=suma(Q())).values_list('cuenta_id', 't'))
    cuentas = sorted(CuentaContableModel.objects.filter(Q(estado='ACTIVA') | Q(pk__in=totales.keys())),
                     key=lambda c: orden_codigo(c.codigo))
    return cuentas_mensuales(
        [{'id': c.id, 'codigo': c.codigo, 'nombre': c.nombre, 'tipo': c.tipo, 'grupo': c.grupo} for c in cuentas],
        totales, saldo_antes(inicio, capilla_id, capillas))


class NotificadorContableDjango(NotificadorContablePort):
    """Implementa el puerto de reservas: el ingreso se registra o anula en la misma transacción que el pago."""

    def __init__(self, caso=None):
        self.caso = caso or IngresoDeReservaUseCase(DjangoContabilidadRepository())

    def reserva_pagada(self, reserva_id):
        try:
            self.caso.registrar(reserva_id)
        except ContabilidadError as exc:
            raise ReservaError(str(exc)) from exc

    def reserva_deja_de_estar_pagada(self, reserva_id):
        try:
            self.caso.anular(reserva_id)
        except ContabilidadError as exc:
            raise ReservaError(str(exc)) from exc
