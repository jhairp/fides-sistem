"""
Casos de uso de partidas de bautismo: registrar, editar y anular.
Python puro: reciben primitivas/diccionarios y un repositorio que cumple BautismoRepositoryPort.

Contexto común de cada ejecución:
- usuario_id: id del usuario autenticado.
- capillas_permitidas: None (sin restricción) o conjunto de ids (str) de capillas en jurisdicción.
- ip_origen: IP del cliente para la auditoría (opcional).
"""
from typing import Any, Dict, Optional, Set

from apps.sacramentos.domain.exceptions import (
    DatosInvalidosError,
    NoEncontradoError,
    PartidaAnuladaError,
    PartidaDuplicadaError,
    SinJurisdiccionError,
)
from apps.sacramentos.domain.value_objects.ubicacion_fisica import UbicacionFisica
from apps.sacramentos.ports.bautismo_repository_port import BautismoRepositoryPort

# Tipo de persona con que se crea cada rol cuando llega como persona nueva
TIPO_PERSONA_POR_ROL = {
    'bautizado': 'FIEL',
    'padre': 'PADRE_MADRE',
    'madre': 'PADRE_MADRE',
    'padrino': 'PADRINO_MADRINA',
    'madrina': 'PADRINO_MADRINA',
}


def _verificar_jurisdiccion(capilla_id: str, capillas_permitidas: Optional[Set[str]]) -> None:
    if capillas_permitidas is not None and str(capilla_id) not in capillas_permitidas:
        raise SinJurisdiccionError("No tiene jurisdicción sobre la capilla de este libro.")


class _BaseBautismoUseCase:
    def __init__(self, repo: BautismoRepositoryPort):
        self.repo = repo

    def _cargar(self, partida_id: str) -> Dict[str, Any]:
        actual = self.repo.obtener_bautismo(partida_id)
        if not actual:
            raise NoEncontradoError("La partida de bautismo no existe.")
        return actual

    def _preparar(self, datos: Dict[str, Any], capillas_permitidas, anterior: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Valida libro, jurisdicción y ubicación única; guarda personas. Devuelve datos listos para persistir."""
        anterior = anterior or {}
        libro = self.repo.obtener_libro(str(datos['libro']))
        if not libro:
            raise DatosInvalidosError("El libro sacramental indicado no existe.")
        if libro['tipo_sacramento'] != 'BAUTISMO':
            raise DatosInvalidosError("El libro indicado no es un libro de bautismos.")
        _verificar_jurisdiccion(libro['capilla_id'], capillas_permitidas)

        try:
            ubicacion = UbicacionFisica(libro['numero_libro'], datos['numero_folio'], datos['numero_partida'])
        except ValueError as e:
            raise DatosInvalidosError(str(e))
        if self.repo.existe_partida(libro['id'], ubicacion.numero_folio, ubicacion.numero_partida,
                                    excluir_partida_id=anterior.get('id')):
            raise PartidaDuplicadaError(f"Ya existe una partida registrada en {ubicacion}.")

        listos = {
            'libro': libro['id'],
            'numero_folio': ubicacion.numero_folio,
            'numero_partida': ubicacion.numero_partida,
            'fecha_sacramento': datos['fecha_sacramento'],
            'observaciones': datos.get('observaciones'),
            'hijo_legitimo': datos.get('hijo_legitimo', True),
            'sacerdote_celebrante': self._resolver_sacerdote(datos.get('sacerdote_celebrante')),
            'sacerdote_certificador': self._resolver_sacerdote(datos.get('sacerdote_certificador')),
        }
        for rol, tipo in TIPO_PERSONA_POR_ROL.items():
            listos[rol] = self._guardar_persona(datos.get(rol), tipo, anterior.get(rol))
        if not listos['bautizado']:
            raise DatosInvalidosError("El bautizado es obligatorio.")
        return listos

    def _resolver_sacerdote(self, ref: Optional[Dict[str, Any]]) -> Optional[str]:
        """Sacerdote existente por id o nuevo explícito (tipo SACERDOTE)."""
        if not ref:
            return None
        if ref.get('id'):
            if not self.repo.existe_persona(str(ref['id'])):
                raise DatosInvalidosError("El sacerdote seleccionado no existe.")
            return str(ref['id'])
        return self.repo.crear_persona(ref['nueva'], 'SACERDOTE')

    def _guardar_persona(self, datos_persona: Optional[Dict[str, Any]], tipo: str,
                         actual_id: Optional[str]) -> Optional[str]:
        """
        Las personas de la partida se registran con los datos escritos (nunca se buscan por nombre).
        Al editar, si los datos no cambiaron se conserva la misma persona; si cambiaron se crea
        una nueva, porque la persona anterior podría estar vinculada a otras partidas.
        """
        # Nota: los cambios dejan personas huérfanas; la Fase 1.3 (Personas) las podrá depurar
        if not datos_persona:
            return None
        if actual_id:
            actual = self.repo.obtener_persona(actual_id)
            if actual and all(_norm(actual.get(k)) == _norm(v) for k, v in datos_persona.items()):
                return actual_id
        return self.repo.crear_persona(datos_persona, tipo)


def _norm(valor) -> str:
    if hasattr(valor, 'isoformat'):
        valor = valor.isoformat()
    return str(valor or '').strip().upper()


class RegistrarBautismoUseCase(_BaseBautismoUseCase):
    def execute(self, datos: Dict[str, Any], usuario_id: Any,
                capillas_permitidas: Optional[Set[str]] = None, ip_origen: Optional[str] = None) -> str:
        listos = self._preparar(datos, capillas_permitidas)
        partida_id = self.repo.crear_bautismo(listos, usuario_id)
        self.repo.registrar_auditoria(partida_id, usuario_id, 'CREACION', None,
                                      self.repo.obtener_bautismo(partida_id), ip_origen=ip_origen)
        return partida_id


class EditarBautismoUseCase(_BaseBautismoUseCase):
    def execute(self, partida_id: str, datos: Dict[str, Any], usuario_id: Any,
                capillas_permitidas: Optional[Set[str]] = None, ip_origen: Optional[str] = None) -> str:
        anterior = self._cargar(partida_id)
        _verificar_jurisdiccion(anterior['capilla_id'], capillas_permitidas)
        if anterior['estado_partida'] == 'ANULADA':
            raise PartidaAnuladaError("No se puede editar una partida ANULADA.")
        listos = self._preparar(datos, capillas_permitidas, anterior={**anterior, 'id': partida_id})
        self.repo.actualizar_bautismo(partida_id, listos, usuario_id)
        self.repo.registrar_auditoria(partida_id, usuario_id, 'MODIFICACION', anterior,
                                      self.repo.obtener_bautismo(partida_id), ip_origen=ip_origen)
        return partida_id


class AnularBautismoUseCase(_BaseBautismoUseCase):
    def execute(self, partida_id: str, motivo: str, usuario_id: Any,
                capillas_permitidas: Optional[Set[str]] = None, ip_origen: Optional[str] = None) -> str:
        motivo = (motivo or '').strip()
        if not motivo:
            raise DatosInvalidosError("El motivo de anulación es obligatorio.")
        anterior = self._cargar(partida_id)
        _verificar_jurisdiccion(anterior['capilla_id'], capillas_permitidas)
        if anterior['estado_partida'] == 'ANULADA':
            raise PartidaAnuladaError("La partida ya está ANULADA.")
        self.repo.anular_bautismo(partida_id, usuario_id)
        self.repo.registrar_auditoria(partida_id, usuario_id, 'ANULACION', anterior,
                                      self.repo.obtener_bautismo(partida_id),
                                      motivo=motivo, ip_origen=ip_origen)
        return partida_id
