"""
Reservas (intenciones/solicitudes) de eventos y sus pagos: Python puro, sin Django.
Una solicitud sin pago no aparta el espacio; el estado se deriva siempre de los pagos válidos.
"""
from decimal import Decimal

from apps.liturgia.domain.evento import EventoError

ESTADOS_RESERVA = ('SOLICITADA', 'PAGO_PARCIAL', 'PAGADA', 'CANCELADA')
ESTADOS_CON_PAGO = ('PAGO_PARCIAL', 'PAGADA')
ORIGENES = ('PRESENCIAL', 'WEB', 'WHATSAPP')
METODOS_PAGO = ('QR', 'EFECTIVO')
ESTADOS_PAGO = ('VALIDO', 'ANULADO')


class ReservaError(EventoError):
    """Regla de negocio de reservas o pagos (HTTP 400)."""


class ReservaNoEncontradaError(ReservaError):
    """Reserva o pago inexistente o fuera de la jurisdicción (HTTP 404)."""


class EspacioOcupadoError(ReservaError):
    """El horario exclusivo ya está pagado por otra reserva (HTTP 400)."""


def monto_total(precio_unitario: Decimal, cantidad: int) -> Decimal:
    if cantidad < 1:
        raise ReservaError("La cantidad debe ser al menos 1.")
    if precio_unitario < 0:
        raise ReservaError("El precio no puede ser negativo.")
    return (Decimal(precio_unitario) * cantidad).quantize(Decimal('0.01'))


def estado_por_pagos(total: Decimal, pagado: Decimal) -> str:
    """0 pagado = SOLICITADA (salvo monto 0, que no tiene nada que pagar); parcial = PAGO_PARCIAL; completo = PAGADA."""
    if pagado >= total:
        return 'PAGADA'
    return 'PAGO_PARCIAL' if pagado > 0 else 'SOLICITADA'


def validar_pago(monto: Decimal, metodo: str, saldo: Decimal, estado_reserva: str) -> None:
    if estado_reserva == 'CANCELADA':
        raise ReservaError("La reserva está cancelada.")
    if metodo not in METODOS_PAGO:
        raise ReservaError("El método de pago es obligatorio: QR o EFECTIVO.")
    if monto is None or monto <= 0:
        raise ReservaError("El monto debe ser mayor a cero.")
    if monto > saldo:
        raise ReservaError(f"El pago supera el saldo pendiente (Bs {saldo}).")


def validar_anulacion(estado_pago: str, motivo: str) -> None:
    if estado_pago != 'VALIDO':
        raise ReservaError("El pago ya está anulado.")
    if not (motivo or '').strip():
        raise ReservaError("Indique el motivo de la anulación.")


def estado_pago_evento(estados_reservas: list[str]):
    """
    Estado agregado de un evento para el calendario (reservas canceladas no cuentan):
    None = sin reservas (celebración de la parroquia); PAGO_PARCIAL si alguna está a medias;
    PAGADA si hay pagadas y ninguna a medias; SOLICITADA si solo hay solicitudes sin pago.
    """
    vivos = [e for e in estados_reservas if e != 'CANCELADA']
    if not vivos:
        return None
    if 'PAGO_PARCIAL' in vivos:
        return 'PAGO_PARCIAL'
    return 'PAGADA' if 'PAGADA' in vivos else 'SOLICITADA'
