"""
Horarios de atención, descansos, bloqueos y disponibilidad: Python puro, sin Django.
Todos los intervalos son (inicio, fin) con datetimes con zona horaria; fin es exclusivo.
"""
from datetime import datetime, time
from typing import Iterable, Optional

from apps.liturgia.domain.evento import EventoError

# OCASIONAL: el personal puede registrar eventos, pero no se ofrece a los feligreses (ej. misa de 19:00)
CLASES_HORARIO = ('ATENCION', 'DESCANSO', 'OCASIONAL')
MOTIVOS_BLOQUEO = ('CANCELACION', 'FERIADO', 'RETIRO', 'MANTENIMIENTO', 'OTRO')
ESTADOS_BLOQUEO = ('ACTIVO', 'ANULADO')

Intervalo = tuple[datetime, datetime]


class FueraDeHorarioError(EventoError):
    """El evento cae fuera del horario de atención, en un descanso o en un bloqueo (HTTP 400)."""


class BloqueoConEventosError(EventoError):
    """No se puede bloquear un rango con eventos programados (HTTP 400). `eventos` los describe."""

    def __init__(self, mensaje: str, eventos: list[dict]):
        super().__init__(mensaje)
        self.eventos = eventos


def validar_rango_horas(hora_inicio: time, hora_fin: time) -> None:
    if hora_fin <= hora_inicio:
        raise EventoError("La hora de fin debe ser posterior a la de inicio.")


def se_solapan(a_ini, a_fin, b_ini, b_fin) -> bool:
    """Sirve para horas (time) y para datetimes; los extremos que solo se tocan no se solapan."""
    return a_ini < b_fin and b_ini < a_fin


def restar(base: Iterable[Intervalo], quitar: Iterable[Intervalo]) -> list[Intervalo]:
    """Intervalos de `base` menos los de `quitar` (ordenados)."""
    resultado = sorted(base)
    for q_ini, q_fin in sorted(quitar):
        nuevo = []
        for ini, fin in resultado:
            if not se_solapan(ini, fin, q_ini, q_fin):
                nuevo.append((ini, fin))
                continue
            if ini < q_ini:
                nuevo.append((ini, q_ini))
            if q_fin < fin:
                nuevo.append((q_fin, fin))
        resultado = nuevo
    return resultado


def validar_en_horario(inicio: datetime, fin: datetime, atencion: list[Intervalo], descansos: list[Intervalo],
                       bloqueos: list[dict]) -> None:
    """
    `atencion` vacío = la capilla no configuró horarios (no se restringe por atención).
    `bloqueos` = [{'inicio', 'fin', 'motivo', 'descripcion'}].
    """
    for b in bloqueos:
        if se_solapan(inicio, fin, b['inicio'], b['fin']):
            detalle = f" ({b['descripcion']})" if b.get('descripcion') else ''
            raise FueraDeHorarioError(f"La capilla está bloqueada en ese horario: {b['motivo']}{detalle}.")
    if atencion and not any(a_ini <= inicio and fin <= a_fin for a_ini, a_fin in atencion):
        raise FueraDeHorarioError("El horario está fuera del horario de atención de la capilla.")
    for d_ini, d_fin in descansos:
        if se_solapan(inicio, fin, d_ini, d_fin):
            raise FueraDeHorarioError("El horario coincide con un descanso de la capilla.")


def espacios_libres(atencion: list[Intervalo], descansos: list[Intervalo], bloqueos: list[dict],
                    ocupados: list[Intervalo], minimo_minutos: int = 0) -> list[Intervalo]:
    """Atención − descansos − bloqueos − ocupados (eventos exclusivos y misas fijas)."""
    quitar = list(descansos) + [(b['inicio'], b['fin']) for b in bloqueos] + list(ocupados)
    libres = restar(atencion, quitar)
    return [(i, f) for i, f in libres if (f - i).total_seconds() >= minimo_minutos * 60]


def verificar_bloqueo_sin_eventos(eventos: list[dict], capilla_nombre: Optional[str] = None) -> None:
    """Regla: un bloqueo se impide mientras haya eventos no cancelados en su rango."""
    if eventos:
        donde = f" en {capilla_nombre}" if capilla_nombre else ''
        raise BloqueoConEventosError(
            f"Hay {len(eventos)} evento(s) programado(s){donde} en ese rango: reprogramelos o cancélelos antes de bloquear.",
            eventos)
