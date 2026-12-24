"""Puerto de intercambios de eventos (sin Django)."""
from abc import ABC, abstractmethod
from typing import Optional


class IntercambioRepositoryPort(ABC):
    @abstractmethod
    def evento(self, evento_id: str) -> Optional[dict]:
        """{'id','sacerdote_id','estado','inicio'} con la fila bloqueada hasta el fin de la transacción, o None."""

    @abstractmethod
    def destinos(self, evento_id: str) -> list[dict]:
        """Otros sacerdotes que pueden recibirlo (activos, de la parroquia, con cuenta): [{'id','nombre','ocupado'}]."""

    @abstractmethod
    def intercambio(self, intercambio_id: str) -> Optional[dict]:
        """{'id','evento_id','solicitante_id','destino_id','estado'} o None."""

    @abstractmethod
    def pendiente(self, evento_id: str) -> Optional[dict]:
        """El pedido PENDIENTE del evento (hay uno como máximo)."""

    @abstractmethod
    def crear(self, evento_id: str, solicitante_id: str, destino_id: str, mensaje: str) -> str:
        """Crea el pedido PENDIENTE; devuelve su id."""

    @abstractmethod
    def cambiar_estado(self, intercambio_id: str, estado: str) -> None:
        """Responde o retira el pedido."""

    @abstractmethod
    def asignar(self, evento_id: str, sacerdote_id: str) -> None:
        """Pasa el evento al sacerdote."""
