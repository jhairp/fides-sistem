from typing import Any, Dict, Optional

from apps.sacramentos.ports.bautismo_repository_port import BautismoRepositoryPort
from .models import (
    AuditoriaPartidaModel,
    LibroSacramentalModel,
    PartidaBaseModel,
    PartidaBautismoModel,
    PersonaModel,
)

ROLES_BAUTISMO = ('bautizado', 'padre', 'madre', 'padrino', 'madrina')
CAMPOS_PERSONA = ('nombres', 'apellido_paterno', 'apellido_materno', 'ci',
                  'fecha_nacimiento', 'lugar_nacimiento', 'sexo',
                  'reg_civil_oficialia', 'reg_civil_libro', 'reg_civil_partida')


def _id(valor):
    return str(valor) if valor else None


class DjangoSacramentoRepository(BautismoRepositoryPort):
    """Adaptador secundario: implementa el puerto de bautismos con el ORM de Django."""

    def obtener_libro(self, libro_id):
        libro = LibroSacramentalModel.objects.filter(pk=libro_id).first()
        if not libro:
            return None
        return {
            'id': str(libro.id),
            'capilla_id': str(libro.capilla_id),
            'tipo_sacramento': libro.tipo_sacramento,
            'numero_libro': libro.numero_libro,
        }

    def existe_partida(self, libro_id, numero_folio, numero_partida, excluir_partida_id=None):
        qs = PartidaBaseModel.objects.filter(
            libro_id=libro_id, numero_folio=numero_folio, numero_partida=numero_partida
        )
        if excluir_partida_id:
            qs = qs.exclude(pk=excluir_partida_id)
        return qs.exists()

    def existe_persona(self, persona_id):
        return PersonaModel.objects.filter(pk=persona_id).exists()

    def crear_persona(self, datos, tipo_persona):
        campos = {k: datos.get(k) for k in CAMPOS_PERSONA if datos.get(k) not in (None, '')}
        # apellido_paterno es obligatorio en BD; padres/padrinos pueden venir solo con nombre
        campos.setdefault('apellido_paterno', '')
        return str(PersonaModel.objects.create(tipo_persona=tipo_persona, **campos).id)

    def obtener_persona(self, persona_id):
        p = PersonaModel.objects.filter(pk=persona_id).values(*CAMPOS_PERSONA).first()
        if p and p.get('fecha_nacimiento'):
            p['fecha_nacimiento'] = p['fecha_nacimiento'].isoformat()
        return p

    def obtener_bautismo(self, partida_id):
        b = (PartidaBautismoModel.objects.select_related('partida', 'partida__libro')
             .filter(pk=partida_id).first())
        if not b:
            return None
        p = b.partida
        instantanea = {
            'libro': str(p.libro_id),
            'capilla_id': str(p.libro.capilla_id),
            'numero_folio': p.numero_folio,
            'numero_partida': p.numero_partida,
            'fecha_sacramento': p.fecha_sacramento.isoformat() if p.fecha_sacramento else None,
            'sacerdote_celebrante': _id(p.sacerdote_celebrante_id),
            'sacerdote_certificador': _id(p.sacerdote_certificador_id),
            'observaciones': p.observaciones,
            'estado_partida': p.estado_partida,
            'hijo_legitimo': b.hijo_legitimo,
        }
        for rol in ROLES_BAUTISMO:
            instantanea[rol] = _id(getattr(b, f'{rol}_id'))
        return instantanea

    def _campos_partida(self, datos):
        return {
            'libro_id': datos['libro'],
            'numero_folio': datos['numero_folio'],
            'numero_partida': datos['numero_partida'],
            'fecha_sacramento': datos['fecha_sacramento'],
            'sacerdote_celebrante_id': datos.get('sacerdote_celebrante'),
            'sacerdote_certificador_id': datos.get('sacerdote_certificador'),
            'observaciones': datos.get('observaciones'),
        }

    def _campos_bautismo(self, datos):
        campos = {f'{rol}_id': datos.get(rol) for rol in ROLES_BAUTISMO}
        campos['hijo_legitimo'] = datos.get('hijo_legitimo', True)
        return campos

    def crear_bautismo(self, datos, usuario_id):
        partida = PartidaBaseModel.objects.create(
            registrado_por_id=usuario_id, **self._campos_partida(datos)
        )
        PartidaBautismoModel.objects.create(partida=partida, **self._campos_bautismo(datos))
        return str(partida.id)

    def actualizar_bautismo(self, partida_id, datos, usuario_id):
        partida = PartidaBaseModel.objects.get(pk=partida_id)
        for campo, valor in {**self._campos_partida(datos), 'modificado_por_id': usuario_id}.items():
            setattr(partida, campo, valor)
        partida.save()
        PartidaBautismoModel.objects.filter(pk=partida_id).update(**self._campos_bautismo(datos))

    def anular_bautismo(self, partida_id, usuario_id):
        partida = PartidaBaseModel.objects.get(pk=partida_id)
        partida.estado_partida = 'ANULADA'
        partida.modificado_por_id = usuario_id
        partida.save(update_fields=['estado_partida', 'modificado_por', 'updated_at'])

    def registrar_auditoria(self, partida_id, usuario_id, accion, datos_anteriores,
                            datos_nuevos, motivo=None, ip_origen=None):
        AuditoriaPartidaModel.objects.create(
            partida_id=partida_id,
            usuario_id=usuario_id,
            accion=accion,
            datos_anteriores=datos_anteriores,
            datos_nuevos=datos_nuevos,
            motivo_justificacion=motivo,
            ip_origen=ip_origen,
        )
