"""Puertos de reservas y pagos (sin Django)."""
from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from typing import Optional


class ReservaRepositoryPort(ABC):
    @abstractmethod
    def evento(self, evento_id: str) -> Optional[dict]:
        """{'id','capilla_id','tipo_evento_capilla_id','inicio','fin','estado','admite_varias'} o None."""

    @abstractmethod
    def buscar_evento(self, capilla_id: str, tipo_evento_capilla_id: str, inicio: datetime) -> Optional[str]:
        """Evento no cancelado del mismo tipo, capilla y hora (para sumar intenciones a una misa)."""

    @abstractmethod
    def precio_unitario(self, evento_id: str) -> Decimal:
        """Precio especial del horario de misa si el evento coincide con la grilla; si no, el de la oferta."""

    @abstractmethod
    def crear(self, datos: dict, usuario) -> str:
        """Crea la reserva SOLICITADA; devuelve su id."""

    @abstractmethod
    def reserva(self, reserva_id: str, bloquear: bool = False) -> Optional[dict]:
        """{'id','evento_id','capilla_id','estado','monto_total','pagado','admite_varias','creo_evento','usuario_id'}.
        `bloquear` = SELECT ... FOR UPDATE (dentro de una transacción)."""

    @abstractmethod
    def otro_pagado_en_horario(self, reserva_id: str) -> bool:
        """¿Hay otro evento exclusivo u ocupado (con pago o sin reservas) que se cruce en la misma capilla?"""

    @abstractmethod
    def registrar_pago(self, reserva_id: str, datos: dict, usuario) -> str:
        """Crea el pago VALIDO; devuelve su id."""

    @abstractmethod
    def pago(self, pago_id: str, bloquear: bool = False) -> Optional[dict]:
        """{'id','reserva_id','capilla_id','estado','monto'} o None."""

    @abstractmethod
    def anular_pago(self, pago_id: str, motivo: str, usuario) -> None:
        """Marca el pago ANULADO con el motivo."""

    @abstractmethod
    def cambiar_estado(self, reserva_id: str, estado: str) -> None:
        """Guarda el estado de la reserva."""

    @abstractmethod
    def reservas_vivas_del_evento(self, evento_id: str, excluir_id: str) -> int:
        """Reservas no canceladas del evento, sin contar `excluir_id`."""

    @abstractmethod
    def cancelar_evento(self, evento_id: str, motivo: str) -> None:
        """Cancela el evento creado por una solicitud que quedó sin reservas."""


class NotificadorContablePort(ABC):
    """La fase de contabilidad registrará aquí el ingreso cuando una reserva quede pagada."""

    @abstractmethod
    def reserva_pagada(self, reserva_id: str) -> None:
        ...

    @abstractmethod
    def reserva_deja_de_estar_pagada(self, reserva_id: str) -> None:
        ...
