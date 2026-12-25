from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional


class EventoRepositoryPort(ABC):
    @abstractmethod
    def obtener(self, evento_id: str) -> Optional[dict]:
        """Datos planos del evento o None."""

    @abstractmethod
    def oferta_tipo(self, tipo_evento_capilla_id: str) -> Optional[dict]:
        """Tipo ofrecido por una capilla: {'capilla_id', 'activo', 'nombre', 'duracion_minutos', 'admite_varias',
        'categoria'} o None."""

    @abstractmethod
    def vinculo_sacerdote(self, capilla_id: str, sacerdote_id: str) -> Optional[str]:
        """'PROPIO' o 'INVITADO' en la parroquia de la capilla; None si no está enlazado."""

    @abstractmethod
    def sacerdote_activo(self, sacerdote_id: str) -> bool:
        """¿Sigue celebrando? Los inactivos y fallecidos solo figuran en los registros sacramentales."""

    @abstractmethod
    def celebrantes(self, capilla_id: str) -> list[str]:
        """Sacerdotes activos a cargo de la capilla (rector, párroco), en el orden de `orden_celebrantes`."""

    @abstractmethod
    def cruces(self, capilla_id: str, sacerdote_id: Optional[str], inicio: datetime, fin: datetime,
               excluir_id: Optional[str], mismo_grupo: Optional[tuple] = None) -> list[str]:
        """
        Descripciones de eventos no cancelados que se solapan en la capilla o con el sacerdote.
        `mismo_grupo` = (tipo_evento_capilla_id, inicio): esos eventos no chocan (varias intenciones en una misa).
        """

    @abstractmethod
    def restricciones(self, capilla_id: str, inicio: datetime, fin: datetime) -> dict:
        """
        Para los días del rango: {'configurado': bool, 'atencion': [(ini, fin)], 'descansos': [(ini, fin)],
        'ocasional': [(ini, fin)] (solo para el personal),
        'bloqueos': [{'inicio', 'fin', 'motivo', 'descripcion'}]} (bloqueos de la capilla y de toda la parroquia).
        """

    @abstractmethod
    def eventos_en_rango(self, capilla_id: Optional[str], inicio: datetime, fin: datetime) -> list[dict]:
        """Eventos no cancelados que se solapan (capilla None = todas): [{'id','titulo','tipo','capilla','inicio'}]."""

    @abstractmethod
    def ocupados_exclusivos(self, capilla_id: str, inicio: datetime, fin: datetime) -> list[tuple]:
        """Intervalos de eventos no cancelados cuyo tipo no admite varias intenciones."""

    @abstractmethod
    def misas_fijas(self, capilla_id: str, inicio: datetime, fin: datetime) -> list[dict]:
        """Misas de la grilla vigentes en el rango: [{'inicio','fin','tipo_evento_capilla','tipo_codigo',
        'tipo_nombre','precio','admite_varias_intenciones'}]."""

    @abstractmethod
    def guardar(self, datos: dict, usuario, evento_id: Optional[str] = None) -> str:
        """Crea o actualiza; devuelve el id."""
