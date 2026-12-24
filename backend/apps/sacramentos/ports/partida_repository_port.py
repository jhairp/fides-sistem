from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class PartidaRepositoryPort(ABC):
    """
    Puerto de salida para persistir partidas sacramentales (bautismo, matrimonio, primera comunión, confirmación).
    `tipo` es el código del TipoSacramento (domain/tipos_sacramento.py).
    Trabaja con primitivas y diccionarios: nunca expone instancias del ORM.
    Los ids se manejan como str.
    """

    @abstractmethod
    def obtener_libro(self, libro_id: str) -> Optional[Dict[str, Any]]:
        """{'id', 'capilla_id', 'tipo_sacramento', 'numero_libro'} o None."""

    @abstractmethod
    def existe_partida(self, libro_id: str, numero_folio: str, numero_partida: str,
                       excluir_partida_id: Optional[str] = None) -> bool:
        pass

    @abstractmethod
    def existe_ci_titular(self, tipo: str, ci: str, excluir_partida_id: Optional[str] = None) -> bool:
        """¿Algún titular de otra partida no anulada de este sacramento tiene ese CI?"""

    @abstractmethod
    def existe_capilla(self, capilla_id: str) -> bool:
        pass

    @abstractmethod
    def existe_persona(self, persona_id: str) -> bool:
        pass

    @abstractmethod
    def vinculo_sacerdote(self, capilla_id: str, persona_id: str) -> Optional[str]:
        """'PROPIO' o 'INVITADO' en la parroquia de la capilla; None si no está enlazado. Sin parroquia: 'PROPIO'."""

    @abstractmethod
    def existe_sacerdote(self, nombre: str) -> bool:
        """¿Hay un sacerdote registrado con ese nombre completo, en cualquier parroquia?"""

    @abstractmethod
    def crear_sacerdote(self, datos: Dict[str, Any], capilla_id: str, vinculo: str, usuario_id: Any) -> str:
        """Crea el sacerdote, lo enlaza a la parroquia de la capilla (si tiene) y devuelve su id."""

    @abstractmethod
    def crear_persona(self, datos: Dict[str, Any], tipo_persona: str) -> str:
        """Crea una persona nueva y devuelve su id."""

    @abstractmethod
    def obtener_persona(self, persona_id: str) -> Optional[Dict[str, Any]]:
        """Datos de la persona (campos de CAMPOS_PERSONA, fechas ISO) o None."""

    @abstractmethod
    def obtener_partida(self, tipo: str, partida_id: str) -> Optional[Dict[str, Any]]:
        """Instantánea plana de la partida (ids como str) o None."""

    @abstractmethod
    def crear_partida(self, tipo: str, datos: Dict[str, Any], usuario_id: Any) -> str:
        """Crea partida base + detalle del tipo y devuelve el id de la partida."""

    @abstractmethod
    def actualizar_partida(self, tipo: str, partida_id: str, datos: Dict[str, Any], usuario_id: Any) -> None:
        pass

    @abstractmethod
    def cambiar_estado_partida(self, partida_id: str, estado: str, usuario_id: Any) -> None:
        pass

    @abstractmethod
    def crear_nota_marginal(self, datos: Dict[str, Any]) -> str:
        """Crea la nota marginal (ids como str) y devuelve su id."""

    @abstractmethod
    def registrar_auditoria(self, partida_id: str, usuario_id: Any, accion: str,
                            datos_anteriores: Optional[Dict[str, Any]],
                            datos_nuevos: Optional[Dict[str, Any]],
                            motivo: Optional[str] = None,
                            ip_origen: Optional[str] = None,
                            tipo_motivo: Optional[str] = None) -> None:
        pass
