"""Dominio de eventos litúrgicos: Python puro, sin Django."""
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Optional, Union

# Catálogo de tipos de evento: el tipo es un registro (TipoEventoModel) y cada capilla
# lo ofrece con su precio (TipoEventoCapillaModel).
CATEGORIAS_TIPO = ('MISA', 'SACRAMENTO', 'BENDICION', 'OTRO')
ESTADOS_TIPO = ('ACTIVO', 'INACTIVO')
ESTADOS = ('PROGRAMADO', 'CELEBRADO', 'CANCELADO')
DURACION_MAXIMA_MIN = 12 * 60
DURACION_MISA_MIN = 60  # toda misa dura 1 hora exacta (decisión 2026-12-25)


class EventoError(Exception):
    """Base de las excepciones de negocio de eventos (HTTP 400)."""


class ChoqueHorarioError(EventoError):
    """El evento se cruza con otro en la misma capilla o con el mismo sacerdote."""


class SinJurisdiccionEventoError(EventoError):
    """La capilla no está en la jurisdicción del usuario (HTTP 403)."""


class EventoNoEncontradoError(EventoError):
    """Evento inexistente o fuera de la jurisdicción (HTTP 404)."""


class TipoNoOfrecidoError(EventoError):
    """El tipo de evento no está activo u ofrecido en la capilla elegida (HTTP 400)."""


def validar_tipo_ofrecido(oferta: Optional[dict], capilla_id: str, exigir_activo: bool) -> None:
    """
    `oferta` = datos planos del tipo ofrecido por una capilla:
    {'capilla_id', 'activo'} (activo = el tipo y la oferta en la capilla están ACTIVO).
    """
    if not oferta or str(oferta['capilla_id']) != str(capilla_id):
        raise TipoNoOfrecidoError("El tipo de evento no se ofrece en la capilla elegida.")
    if exigir_activo and not oferta['activo']:
        raise TipoNoOfrecidoError("El tipo de evento no está activo en la capilla elegida.")


def validar_misa(inicio: Union[datetime, time], duracion_minutos: int) -> None:
    """Las misas empiezan en hora en punto (8:00, no 8:15 ni 8:30) y duran exactamente 1 hora (decisión 2026-12-25)."""
    if inicio.minute or inicio.second or inicio.microsecond:
        raise EventoError("Las misas empiezan en hora en punto: por ejemplo 8:00, no 8:15 ni 8:30.")
    if duracion_minutos != DURACION_MISA_MIN:
        raise EventoError("Las misas duran exactamente 1 hora.")


def orden_celebrantes(es_sede: bool) -> tuple:
    """Rol que celebra por defecto en una capilla: su rector; en la sede, el párroco si lo hay (decisión 2026-12-24)."""
    return ('PARROCO', 'RECTOR') if es_sede else ('RECTOR', 'PARROCO')


@dataclass(frozen=True)
class Evento:
    capilla_id: str
    tipo_evento_capilla_id: str
    titulo: str
    inicio: datetime
    duracion_minutos: int
    estado: str = 'PROGRAMADO'
    sacerdote_id: Optional[str] = None

    @property
    def fin(self) -> datetime:
        return self.inicio + timedelta(minutes=self.duracion_minutos)

    def validar(self, ahora: datetime) -> None:
        if self.estado not in ESTADOS:
            raise EventoError(f"Estado inválido: {self.estado}.")
        if not self.titulo.strip():
            raise EventoError("El título es obligatorio.")
        if not 1 <= self.duracion_minutos <= DURACION_MAXIMA_MIN:
            raise EventoError("La duración debe estar entre 1 minuto y 12 horas.")
        if self.estado == 'CELEBRADO' and self.inicio > ahora:
            raise EventoError("No se puede marcar como celebrado un evento que aún no ocurrió.")
