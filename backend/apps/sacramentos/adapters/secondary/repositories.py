from typing import Any, Dict, Optional

from django.db.models import Q

from apps.sacramentos.domain.tipos_sacramento import BAUTISMO, COMUNION, CONFIRMACION, MATRIMONIO
from apps.sacramentos.ports.partida_repository_port import PartidaRepositoryPort
from .models import (
    AuditoriaPartidaModel,
    CapillaModel,
    LibroSacramentalModel,
    NotaMarginalModel,
    PartidaBaseModel,
    PartidaBautismoModel,
    PartidaComunionModel,
    PartidaConfirmacionModel,
    PartidaMatrimonioModel,
    PersonaModel,
    SacerdoteParroquiaModel,
)
from .sacerdotes import existe_sacerdote, vinculo_sacerdote

# Modelo de detalle y configuración por tipo de sacramento
DETALLE = {
    BAUTISMO.codigo: (PartidaBautismoModel, BAUTISMO),
    MATRIMONIO.codigo: (PartidaMatrimonioModel, MATRIMONIO),
    COMUNION.codigo: (PartidaComunionModel, COMUNION),
    CONFIRMACION.codigo: (PartidaConfirmacionModel, CONFIRMACION),
}
CAMPOS_PERSONA = ('nombres', 'apellido_paterno', 'apellido_materno', 'ci',
                  'fecha_nacimiento', 'lugar_nacimiento', 'sexo',
                  'reg_civil_oficialia', 'reg_civil_libro', 'reg_civil_partida')


def _id(valor):
    return str(valor) if valor else None


def _plano(valor):
    return valor.isoformat() if hasattr(valor, 'isoformat') else valor


class DjangoSacramentoRepository(PartidaRepositoryPort):
    """Adaptador secundario: implementa el puerto de partidas con el ORM de Django."""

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

    def existe_ci_titular(self, tipo, ci, excluir_partida_id=None):
        modelo, conf = DETALLE[tipo]
        filtro = Q()
        for rol in conf.titulares:
            filtro |= Q(**{f'{rol}__ci__iexact': ci})
        qs = modelo.objects.filter(filtro).exclude(partida__estado_partida='ANULADA')
        if excluir_partida_id:
            qs = qs.exclude(pk=excluir_partida_id)
        return qs.exists()

    def existe_capilla(self, capilla_id):
        return CapillaModel.objects.filter(pk=capilla_id).exists()

    def existe_persona(self, persona_id):
        return PersonaModel.objects.filter(pk=persona_id).exists()

    def vinculo_sacerdote(self, capilla_id, persona_id):
        return vinculo_sacerdote(capilla_id, persona_id)

    def existe_sacerdote(self, nombre):
        return existe_sacerdote(nombre)

    def crear_sacerdote(self, datos, capilla_id, vinculo, usuario_id):
        persona_id = self.crear_persona(datos, 'SACERDOTE')
        parroquia_id = CapillaModel.objects.values_list('parroquia_id', flat=True).get(pk=capilla_id)
        if parroquia_id:
            SacerdoteParroquiaModel.objects.create(persona_id=persona_id, parroquia_id=parroquia_id, vinculo=vinculo,
                                                   registrado_por_id=usuario_id)
        return persona_id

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

    def obtener_partida(self, tipo, partida_id):
        modelo, conf = DETALLE[tipo]
        b = modelo.objects.select_related('partida', 'partida__libro').filter(pk=partida_id).first()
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
            'nota_interna': p.nota_interna,
            'estado_partida': p.estado_partida,
        }
        for campo in conf.campos:
            instantanea[campo] = _plano(getattr(b, campo))
        for rol in (*conf.roles, *conf.capillas):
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
            'nota_interna': datos.get('nota_interna'),
        }

    def _campos_detalle(self, conf, datos):
        campos = {f'{rol}_id': datos.get(rol) for rol in (*conf.roles, *conf.capillas)}
        campos.update({c: datos[c] for c in conf.campos if c in datos})
        return campos

    def crear_partida(self, tipo, datos, usuario_id):
        modelo, conf = DETALLE[tipo]
        partida = PartidaBaseModel.objects.create(
            registrado_por_id=usuario_id, **self._campos_partida(datos)
        )
        modelo.objects.create(partida=partida, **self._campos_detalle(conf, datos))
        return str(partida.id)

    def actualizar_partida(self, tipo, partida_id, datos, usuario_id):
        modelo, conf = DETALLE[tipo]
        partida = PartidaBaseModel.objects.get(pk=partida_id)
        for campo, valor in {**self._campos_partida(datos), 'modificado_por_id': usuario_id}.items():
            setattr(partida, campo, valor)
        partida.save()
        modelo.objects.filter(pk=partida_id).update(**self._campos_detalle(conf, datos))

    def cambiar_estado_partida(self, partida_id, estado, usuario_id):
        partida = PartidaBaseModel.objects.get(pk=partida_id)
        partida.estado_partida = estado
        partida.modificado_por_id = usuario_id
        partida.save(update_fields=['estado_partida', 'modificado_por', 'updated_at'])

    def crear_nota_marginal(self, datos):
        return str(NotaMarginalModel.objects.create(
            partida_bautismo_id=datos['partida_bautismo'],
            tipo_anotacion=datos['tipo_anotacion'],
            descripcion=datos['descripcion'],
            fecha_decreto=datos['fecha_decreto'],
            autorizado_por_id=datos['autorizado_por'],
            partida_origen_id=datos.get('partida_origen'),
        ).id)

    def registrar_auditoria(self, partida_id, usuario_id, accion, datos_anteriores,
                            datos_nuevos, motivo=None, ip_origen=None, tipo_motivo=None):
        AuditoriaPartidaModel.objects.create(
            tipo_motivo=tipo_motivo,
            partida_id=partida_id,
            usuario_id=usuario_id,
            accion=accion,
            datos_anteriores=datos_anteriores,
            datos_nuevos=datos_nuevos,
            motivo_justificacion=motivo,
            ip_origen=ip_origen,
        )
