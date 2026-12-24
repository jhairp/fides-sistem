"""
Casos de uso de partidas sacramentales (bautismo, matrimonio, primera comunión, confirmación): registrar, editar y anular.
Python puro: reciben primitivas/diccionarios, un repositorio que cumple PartidaRepositoryPort
y el TipoSacramento que indica roles, obligatorios y campos propios.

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
from apps.sacramentos.domain.sacerdotes import INVITADO, PROPIO, validar_vinculo
from apps.sacramentos.domain.value_objects.ubicacion_fisica import UbicacionFisica
from apps.sacramentos.domain.tipos_sacramento import MOTIVOS_EDICION, TipoSacramento
from apps.sacramentos.ports.partida_repository_port import PartidaRepositoryPort

def _verificar_jurisdiccion(capilla_id: str, capillas_permitidas: Optional[Set[str]]) -> None:
    if capillas_permitidas is not None and str(capilla_id) not in capillas_permitidas:
        raise SinJurisdiccionError("No tiene jurisdicción sobre la capilla de este libro.")


def resolver_sacerdote(repo: PartidaRepositoryPort, ref: Optional[Dict[str, Any]], capilla_id: str, usuario_id: Any,
                       admite_invitado: bool, puede_enlazar_propios: bool, anterior_id: Optional[str] = None) -> Optional[str]:
    """
    Sacerdote de la parroquia de la capilla por id, o nuevo explícito: queda propio si lo registra quien puede
    enlazarlos y, si no, invitado. `anterior_id` = el que la partida ya tenía: se conserva aunque ya no esté enlazado.
    """
    if not ref:
        return None
    if ref.get('id'):
        elegido = str(ref['id'])
        if elegido != anterior_id:
            validar_vinculo(repo.vinculo_sacerdote(capilla_id, elegido), admite_invitado)
        return elegido
    vinculo = PROPIO if puede_enlazar_propios else INVITADO
    validar_vinculo(vinculo, admite_invitado)
    nombre = ' '.join(filter(None, (ref['nueva'].get(k) for k in ('nombres', 'apellido_paterno', 'apellido_materno'))))
    if repo.existe_sacerdote(nombre):
        raise DatosInvalidosError(f"{nombre} ya está registrado. Elíjalo de la lista; si es de otra parroquia, "
                                  "agréguelo como padre invitado en Parroquias.")
    return repo.crear_sacerdote(ref['nueva'], capilla_id, vinculo, usuario_id)


class _BasePartidaUseCase:
    def __init__(self, repo: PartidaRepositoryPort, tipo: TipoSacramento):
        self.repo = repo
        self.tipo = tipo

    def _cargar(self, partida_id: str) -> Dict[str, Any]:
        actual = self.repo.obtener_partida(self.tipo.codigo, partida_id)
        if not actual:
            raise NoEncontradoError(f"La partida de {self.tipo.nombre} no existe.")
        return actual

    def _preparar(self, datos: Dict[str, Any], usuario_id, capillas_permitidas, anterior: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Valida libro, jurisdicción y ubicación única; guarda personas. Devuelve datos listos para persistir."""
        anterior = anterior or {}
        libro = self.repo.obtener_libro(str(datos['libro']))
        if not libro:
            raise DatosInvalidosError("El libro sacramental indicado no existe.")
        if libro['tipo_sacramento'] != self.tipo.codigo:
            raise DatosInvalidosError(f"El libro indicado no es un libro de {self.tipo.nombre}.")
        _verificar_jurisdiccion(libro['capilla_id'], capillas_permitidas)

        try:
            ubicacion = UbicacionFisica(libro['numero_libro'], datos['numero_folio'], datos['numero_partida'])
        except ValueError as e:
            raise DatosInvalidosError(str(e))
        if self.repo.existe_partida(libro['id'], ubicacion.numero_folio, ubicacion.numero_partida,
                                    excluir_partida_id=anterior.get('id')):
            raise PartidaDuplicadaError(f"Ya existe una partida registrada en {ubicacion}.")
        self._verificar_ci(datos, anterior.get('id'))

        def sacerdote(campo, admite_invitado):
            return resolver_sacerdote(
                self.repo, datos.get(campo), libro['capilla_id'], usuario_id, admite_invitado,
                bool(datos.get('puede_enlazar_propios')),
                anterior.get(campo) if anterior.get('capilla_id') == libro['capilla_id'] else None)

        listos = {
            'libro': libro['id'],
            'numero_folio': ubicacion.numero_folio,
            'numero_partida': ubicacion.numero_partida,
            'fecha_sacramento': datos['fecha_sacramento'],
            'observaciones': datos.get('observaciones'),
            'nota_interna': datos.get('nota_interna'),
            'sacerdote_celebrante': sacerdote('sacerdote_celebrante', admite_invitado=True),
            'sacerdote_certificador': sacerdote('sacerdote_certificador', admite_invitado=False),
        }
        listos.update({campo: datos.get(campo) for campo in self.tipo.campos if campo in datos})
        for rol, tipo_persona in self.tipo.roles.items():
            listos[rol] = self._guardar_persona(datos.get(rol), tipo_persona, anterior.get(rol))
        for campo in self.tipo.capillas:
            capilla = datos.get(campo)
            if capilla and not self.repo.existe_capilla(str(capilla)):
                raise DatosInvalidosError("La parroquia de bautismo seleccionada no existe.")
            listos[campo] = str(capilla) if capilla else None
        faltan = [rol for rol in self.tipo.obligatorios if not listos[rol]]
        if faltan:
            raise DatosInvalidosError(f"Faltan datos obligatorios: {', '.join(faltan)}.")
        return listos

    def _verificar_ci(self, datos: Dict[str, Any], excluir_partida_id: Optional[str]) -> None:
        """El CI de un titular no puede repetirse entre titulares ni en otra partida activa del mismo sacramento."""
        vistos = set()
        for rol in self.tipo.titulares:
            ci = _norm((datos.get(rol) or {}).get('ci'))
            if not ci:
                continue
            if ci in vistos:
                raise PartidaDuplicadaError(f"El carnet {ci} está repetido entre los titulares de la partida.")
            vistos.add(ci)
            if self.repo.existe_ci_titular(self.tipo.codigo, ci, excluir_partida_id=excluir_partida_id):
                raise PartidaDuplicadaError(
                    f"Ya existe una partida de {self.tipo.nombre} registrada con el carnet {ci}.")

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


class RegistrarPartidaUseCase(_BasePartidaUseCase):
    def execute(self, datos: Dict[str, Any], usuario_id: Any,
                capillas_permitidas: Optional[Set[str]] = None, ip_origen: Optional[str] = None) -> str:
        listos = self._preparar(datos, usuario_id, capillas_permitidas)
        partida_id = self.repo.crear_partida(self.tipo.codigo, listos, usuario_id)
        self.repo.registrar_auditoria(partida_id, usuario_id, 'CREACION', None,
                                      self.repo.obtener_partida(self.tipo.codigo, partida_id), ip_origen=ip_origen)
        return partida_id


class EditarPartidaUseCase(_BasePartidaUseCase):
    """Toda edición exige un motivo (tipo de MOTIVOS_EDICION + especificación) que queda en la auditoría."""

    def execute(self, partida_id: str, datos: Dict[str, Any], usuario_id: Any,
                capillas_permitidas: Optional[Set[str]] = None, ip_origen: Optional[str] = None) -> str:
        motivo = datos.get('motivo_edicion') or {}
        tipo_motivo = motivo.get('tipo')
        detalle = (motivo.get('detalle') or '').strip()
        if tipo_motivo not in MOTIVOS_EDICION:
            raise DatosInvalidosError("Seleccione el motivo de la edición.")
        if not detalle:
            raise DatosInvalidosError("Especifique el motivo de la edición.")
        anterior = self._cargar(partida_id)
        _verificar_jurisdiccion(anterior['capilla_id'], capillas_permitidas)
        if anterior['estado_partida'] == 'ANULADA':
            raise PartidaAnuladaError("No se puede editar una partida ANULADA.")
        listos = self._preparar(datos, usuario_id, capillas_permitidas, anterior={**anterior, 'id': partida_id})
        self.repo.actualizar_partida(self.tipo.codigo, partida_id, listos, usuario_id)
        self.repo.registrar_auditoria(partida_id, usuario_id, 'MODIFICACION', anterior,
                                      self.repo.obtener_partida(self.tipo.codigo, partida_id),
                                      motivo=f"{MOTIVOS_EDICION[tipo_motivo].upper()}: {detalle}",
                                      ip_origen=ip_origen, tipo_motivo=tipo_motivo)
        return partida_id


class AnularPartidaUseCase(_BasePartidaUseCase):
    def execute(self, partida_id: str, motivo: str, usuario_id: Any,
                capillas_permitidas: Optional[Set[str]] = None, ip_origen: Optional[str] = None) -> str:
        motivo = (motivo or '').strip()
        if not motivo:
            raise DatosInvalidosError("El motivo de anulación es obligatorio.")
        anterior = self._cargar(partida_id)
        _verificar_jurisdiccion(anterior['capilla_id'], capillas_permitidas)
        if anterior['estado_partida'] == 'ANULADA':
            raise PartidaAnuladaError("La partida ya está ANULADA.")
        self.repo.cambiar_estado_partida(partida_id, 'ANULADA', usuario_id)
        self.repo.registrar_auditoria(partida_id, usuario_id, 'ANULACION', anterior,
                                      self.repo.obtener_partida(self.tipo.codigo, partida_id),
                                      motivo=motivo, ip_origen=ip_origen)
        return partida_id


class ReactivarPartidaUseCase(_BasePartidaUseCase):
    """Revierte una anulación (ANULADA -> ACTIVA) con motivo; queda en auditoría como MODIFICACION."""

    def execute(self, partida_id: str, motivo: str, usuario_id: Any,
                capillas_permitidas: Optional[Set[str]] = None, ip_origen: Optional[str] = None) -> str:
        motivo = (motivo or '').strip()
        if not motivo:
            raise DatosInvalidosError("El motivo de reactivación es obligatorio.")
        anterior = self._cargar(partida_id)
        _verificar_jurisdiccion(anterior['capilla_id'], capillas_permitidas)
        if anterior['estado_partida'] != 'ANULADA':
            raise DatosInvalidosError("Solo se puede reactivar una partida ANULADA.")
        self.repo.cambiar_estado_partida(partida_id, 'ACTIVA', usuario_id)
        # ponytail: sin acción REACTIVACION en auditoría para no migrar; el motivo lo identifica
        self.repo.registrar_auditoria(partida_id, usuario_id, 'MODIFICACION', anterior,
                                      self.repo.obtener_partida(self.tipo.codigo, partida_id),
                                      motivo=f"REACTIVACIÓN: {motivo}", ip_origen=ip_origen)
        return partida_id
