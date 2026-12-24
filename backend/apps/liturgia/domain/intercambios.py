"""Intercambio de un evento: el sacerdote asignado pide a otro que lo celebre y este confirma. Python puro."""
from datetime import datetime

from apps.liturgia.domain.evento import EventoError

ESTADOS_INTERCAMBIO = ('PENDIENTE', 'ACEPTADO', 'RECHAZADO', 'RETIRADO')


class IntercambioError(EventoError):
    """El intercambio no se puede pedir o responder (HTTP 400)."""


def sigue_vigente(intercambio: dict, evento: dict, ahora: datetime) -> bool:
    """Un pedido caduca si el evento pasó, se canceló o el personal ya lo asignó a otro."""
    return (intercambio['estado'] == 'PENDIENTE' and evento['estado'] == 'PROGRAMADO' and evento['inicio'] > ahora
            and str(evento['sacerdote_id']) == str(intercambio['solicitante_id']))


def validar_evento_intercambiable(evento: dict, ahora: datetime) -> None:
    if evento['estado'] != 'PROGRAMADO' or evento['inicio'] <= ahora:
        raise IntercambioError("Solo se intercambian eventos programados que aún no empezaron.")


def validar_destino(destino: dict | None) -> None:
    """`destino` = {'nombre', 'ocupado'} o None si no puede celebrar en esa capilla."""
    if destino is None:
        raise IntercambioError("Ese sacerdote no puede recibir el evento: debe estar activo, ser de la parroquia y tener cuenta.")
    if destino['ocupado']:
        raise IntercambioError(f"{destino['nombre']} ya celebra otro evento a esa hora.")
