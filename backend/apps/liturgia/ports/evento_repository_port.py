from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional


class EventoRepositoryPort(ABC):
    @abstractmethod
    def obtener(self, evento_id: str) -> Optional[dict]:
        """Datos planos del evento o None."""

    @abstractmethod
    def cruces(self, capilla_id: str, sacerdote_id: Optional[str], inicio: datetime, fin: datetime,
               excluir_id: Optional[str]) -> list[str]:
        """Descripciones de eventos no cancelados que se solapan en la capilla o con el sacerdote."""

    @abstractmethod
    def guardar(self, datos: dict, usuario, evento_id: Optional[str] = None) -> str:
        """Crea o actualiza; devuelve el id."""
