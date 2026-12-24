"""
Caso de uso: registrar una nota marginal sobre una partida de bautismo del sistema.
Las notas son inmutables: para corregir se emite otra de tipo RECTIFICACION.
Cada nota se audita como MODIFICACION de la partida de bautismo anotada.
"""
from typing import Any, Dict, Optional, Set

from apps.sacramentos.application.use_cases.partida_use_cases import _verificar_jurisdiccion, resolver_sacerdote
from apps.sacramentos.domain.exceptions import DatosInvalidosError, NoEncontradoError, PartidaAnuladaError
from apps.sacramentos.ports.partida_repository_port import PartidaRepositoryPort

TIPOS_ANOTACION = ('MATRIMONIO', 'CONFIRMACION', 'ORDEN_SACERDOTAL', 'RECTIFICACION', 'NULIDAD')


class RegistrarNotaMarginalUseCase:
    def __init__(self, repo: PartidaRepositoryPort):
        self.repo = repo

    def execute(self, datos: Dict[str, Any], usuario_id: Any, capillas_permitidas: Optional[Set[str]] = None,
                ip_origen: Optional[str] = None, celebrante_id: Optional[str] = None) -> str:
        bautismo_id = str(datos['partida_bautismo'])
        bautismo = self.repo.obtener_partida('BAUTISMO', bautismo_id)
        if not bautismo:
            raise NoEncontradoError("La partida de bautismo indicada no existe.")
        _verificar_jurisdiccion(bautismo['capilla_id'], capillas_permitidas)
        if bautismo['estado_partida'] == 'ANULADA':
            raise PartidaAnuladaError("No se puede anotar una partida de bautismo ANULADA.")
        if datos['tipo_anotacion'] not in TIPOS_ANOTACION:
            raise DatosInvalidosError("Tipo de anotación no válido.")
        descripcion = (datos.get('descripcion') or '').strip()
        if not descripcion:
            raise DatosInvalidosError("La descripción de la nota es obligatoria.")

        ref = datos.get('autorizado_por')
        if not ref:
            raise DatosInvalidosError("Indique el sacerdote que autoriza la nota.")
        # La nota de matrimonio la autoriza quien lo celebró, que puede ser de otra parroquia
        autorizado_por = resolver_sacerdote(
            self.repo, ref, bautismo['capilla_id'], usuario_id, admite_invitado=False,
            puede_enlazar_propios=bool(datos.get('puede_enlazar_propios')), anterior_id=celebrante_id)

        nota = {
            'partida_bautismo': bautismo_id,
            'tipo_anotacion': datos['tipo_anotacion'],
            'descripcion': descripcion,
            'fecha_decreto': datos['fecha_decreto'],
            'autorizado_por': autorizado_por,
            'partida_origen': str(datos['partida_origen']) if datos.get('partida_origen') else None,
        }
        nota_id = self.repo.crear_nota_marginal(nota)
        self.repo.registrar_auditoria(
            bautismo_id, usuario_id, 'MODIFICACION', bautismo,
            {**bautismo, 'nota_marginal': {**nota, 'id': nota_id, 'fecha_decreto': str(nota['fecha_decreto'])}},
            motivo=f"NOTA MARGINAL: {nota['tipo_anotacion']}", ip_origen=ip_origen,
        )
        return nota_id


class RegistrarMatrimonioConNotasUseCase:
    """
    Registra el matrimonio y, si se indicaron las partidas de bautismo de los contrayentes
    (bautismo_novio / bautismo_novia), anota en cada una la nota marginal de MATRIMONIO.
    Autoriza la nota el sacerdote celebrante (o el que certifica si no hay celebrante).
    """

    def __init__(self, registrar_partida, notas: RegistrarNotaMarginalUseCase):
        self.registrar_partida = registrar_partida
        self.notas = notas

    def execute(self, datos: Dict[str, Any], usuario_id: Any,
                capillas_permitidas: Optional[Set[str]] = None, ip_origen: Optional[str] = None) -> str:
        datos = dict(datos)
        bautismos = {'novio': datos.pop('bautismo_novio', None), 'novia': datos.pop('bautismo_novia', None)}
        partida_id = self.registrar_partida.execute(datos, usuario_id, capillas_permitidas, ip_origen)
        if not any(bautismos.values()):
            return partida_id

        guardada = self.registrar_partida.repo.obtener_partida('MATRIMONIO', partida_id)
        sacerdote = guardada.get('sacerdote_celebrante') or guardada.get('sacerdote_certificador')
        if not sacerdote:
            raise DatosInvalidosError(
                "Para anotar el matrimonio en las partidas de bautismo indique el sacerdote celebrante.")
        conyuge = {'novio': 'novia', 'novia': 'novio'}
        for quien, bautismo_id in bautismos.items():
            if not bautismo_id:
                continue
            otro = datos[conyuge[quien]]
            nombre_otro = ' '.join(filter(None, [otro.get('nombres'), otro.get('apellido_paterno'),
                                                 otro.get('apellido_materno')]))
            self.notas.execute({
                'partida_bautismo': bautismo_id,
                'tipo_anotacion': 'MATRIMONIO',
                'descripcion': f"CONTRAJO MATRIMONIO CON {nombre_otro} EL {datos['fecha_sacramento']}, "
                               f"FOLIO {datos['numero_folio']}, PARTIDA {datos['numero_partida']}.",
                'fecha_decreto': datos['fecha_sacramento'],
                'autorizado_por': {'id': sacerdote},
                'partida_origen': partida_id,
            }, usuario_id, capillas_permitidas, ip_origen, celebrante_id=sacerdote)
        return partida_id
