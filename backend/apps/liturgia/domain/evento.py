"""Dominio de eventos litúrgicos: Python puro, sin Django."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

TIPOS = (
    'MISA', 'MISA_DIFUNTOS', 'MISA_SALUD', 'ACCION_GRACIAS', 'BAUTISMO_COLECTIVO',
    'PRIMERA_COMUNION', 'CONFIRMACION', 'MATRIMONIO', 'OTRO',
)
ESTADOS = ('PROGRAMADO', 'CELEBRADO', 'CANCELADO')
DURACION_MAXIMA_MIN = 12 * 60


class EventoError(Exception):
    """Base de las excepciones de negocio de eventos (HTTP 400)."""


class ChoqueHorarioError(EventoError):
    """El evento se cruza con otro en la misma capilla o con el mismo sacerdote."""


class SinJurisdiccionEventoError(EventoError):
    """La capilla no está en la jurisdicción del usuario (HTTP 403)."""


class EventoNoEncontradoError(EventoError):
    """Evento inexistente o fuera de la jurisdicción (HTTP 404)."""


@dataclass(frozen=True)
class Evento:
    capilla_id: str
    tipo: str
    titulo: str
    inicio: datetime
    duracion_minutos: int
    estado: str = 'PROGRAMADO'
    sacerdote_id: Optional[str] = None

    @property
    def fin(self) -> datetime:
        return self.inicio + timedelta(minutes=self.duracion_minutos)

    def validar(self, ahora: datetime) -> None:
        if self.tipo not in TIPOS:
            raise EventoError(f"Tipo de evento inválido: {self.tipo}.")
        if self.estado not in ESTADOS:
            raise EventoError(f"Estado inválido: {self.estado}.")
        if not self.titulo.strip():
            raise EventoError("El título es obligatorio.")
        if not 1 <= self.duracion_minutos <= DURACION_MAXIMA_MIN:
            raise EventoError("La duración debe estar entre 1 minuto y 12 horas.")
        if self.estado == 'CELEBRADO' and self.inicio > ahora:
            raise EventoError("No se puede marcar como celebrado un evento que aún no ocurrió.")
