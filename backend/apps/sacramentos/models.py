"""
Exposición de modelos ORM para Django App 'sacramentos' desde la capa de Adaptadores Secundarios.
"""

from .adapters.secondary.models import (
    ParroquiaModel,
    CapillaModel,
    CapillaFotoModel,
    PersonaModel,
    SacerdoteParroquiaModel,
    LibroSacramentalModel,
    PartidaBaseModel,
    PartidaBautismoModel,
    PartidaMatrimonioModel,
    PartidaComunionModel,
    PartidaConfirmacionModel,
    PlantillaCertificadoModel,
    ImpresionCertificadoModel,
    PrecioCertificadoModel,
    NotaMarginalModel,
    AuditoriaPartidaModel,
    AuditoriaCambioModel,
)

__all__ = [
    'ParroquiaModel',
    'CapillaModel',
    'CapillaFotoModel',
    'PersonaModel',
    'SacerdoteParroquiaModel',
    'LibroSacramentalModel',
    'PartidaBaseModel',
    'PartidaBautismoModel',
    'PartidaMatrimonioModel',
    'PartidaComunionModel',
    'PartidaConfirmacionModel',
    'PlantillaCertificadoModel',
    'ImpresionCertificadoModel',
    'PrecioCertificadoModel',
    'NotaMarginalModel',
    'AuditoriaPartidaModel',
    'AuditoriaCambioModel',
]
