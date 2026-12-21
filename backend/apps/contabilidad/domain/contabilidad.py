"""
Reglas contables puras (sin Django): validación de movimientos, meses cerrados y el informe de cuentas mensuales
con el formato del libro diario del Santuario (saldo del mes anterior, ingresos y egresos por cuenta, saldo).
"""
from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import Iterable, Optional

TIPOS_CUENTA = ('INGRESO', 'EGRESO')
GRUPOS_CUENTA = ('INGRESOS_GENERALES', 'EGRESOS_ADMINISTRATIVOS', 'EGRESOS_OPERATIVOS')
ESTADOS_CUENTA = ('ACTIVA', 'INACTIVA')
ORIGENES_MOVIMIENTO = ('RESERVA', 'MANUAL', 'IMPORTACION', 'CERTIFICADO')
ESTADOS_MOVIMIENTO = ('VALIDO', 'ANULADO')
ESTADOS_CIERRE = ('CERRADO', 'REABIERTO')
# Tipos de evento sin cuenta asignada: su ingreso va a Donación hasta que el administrador les asigne una
CUENTA_INGRESO_POR_DEFECTO = '1.1.14'


class ContabilidadError(Exception):
    """Regla contable incumplida (HTTP 400)."""


class MesCerradoError(ContabilidadError):
    pass


class MovimientoNoEncontradoError(ContabilidadError):
    """HTTP 404 (también fuera de la jurisdicción del usuario)."""


def rango_mes(anio: int, mes: int) -> tuple[date, date]:
    if not (1 <= mes <= 12 and 2000 <= anio <= 2100):
        raise ContabilidadError("Mes o año no válido.")
    return date(anio, mes, 1), date(anio, mes, monthrange(anio, mes)[1])


def validar_movimiento(monto: Decimal, cuenta: Optional[dict], fecha: date, hoy: date, mes_cerrado: bool) -> None:
    if cuenta is None:
        raise ContabilidadError("Elija una cuenta contable.")
    if cuenta['estado'] != 'ACTIVA':
        raise ContabilidadError("La cuenta contable está inactiva.")
    if monto is None or monto <= 0:
        raise ContabilidadError("El monto debe ser mayor a cero.")
    if fecha > hoy:
        raise ContabilidadError("La fecha no puede ser futura.")
    if mes_cerrado:
        raise MesCerradoError(f"El mes {fecha.month:02d}/{fecha.year} está cerrado; no admite movimientos nuevos.")


def validar_anulacion(estado: str, motivo: str, origen: str, mes_cerrado: bool) -> None:
    if estado != 'VALIDO':
        raise ContabilidadError("El movimiento ya está anulado.")
    if origen == 'RESERVA':
        raise ContabilidadError("Es el ingreso de una reserva: anule el pago de la reserva y se anulará solo.")
    if not (motivo or '').strip():
        raise ContabilidadError("Indique el motivo de la anulación.")
    if mes_cerrado:
        raise MesCerradoError("El mes del movimiento está cerrado; no admite anulaciones.")


def validar_cierre(inicio_mes: date, hoy: date, cerrado: bool) -> None:
    if inicio_mes > hoy:
        raise ContabilidadError("No se puede cerrar un mes que todavía no empezó.")
    if cerrado:
        raise ContabilidadError("El mes ya está cerrado.")


def cuentas_mensuales(cuentas: Iterable[dict], totales: dict, saldo_anterior: Decimal) -> dict:
    """
    cuentas: [{id, codigo, nombre, tipo, grupo}] (en el orden del plan); totales: {cuenta_id: Decimal}.
    Devuelve los grupos con cada cuenta y su total (incluidas las de 0, como en el libro), totales y saldo.
    """
    grupos: dict = {}
    for c in cuentas:
        total = totales.get(c['id'], Decimal('0'))
        g = grupos.setdefault(c['grupo'], {'grupo': c['grupo'], 'tipo': c['tipo'], 'cuentas': [], 'total': Decimal('0')})
        g['cuentas'].append({'codigo': c['codigo'], 'nombre': c['nombre'], 'total': total})
        g['total'] += total
    lista = [grupos[g] for g in GRUPOS_CUENTA if g in grupos]
    ingresos = sum((g['total'] for g in lista if g['tipo'] == 'INGRESO'), Decimal('0'))
    egresos = sum((g['total'] for g in lista if g['tipo'] == 'EGRESO'), Decimal('0'))
    return {'saldo_anterior': saldo_anterior, 'grupos': lista, 'total_ingresos': ingresos, 'total_egresos': egresos,
            'saldo': saldo_anterior + ingresos - egresos}


def orden_codigo(codigo: str) -> tuple:
    """'1.1.10' va después de '1.1.9'."""
    return tuple(int(p) if p.isdigit() else 0 for p in codigo.split('.'))
