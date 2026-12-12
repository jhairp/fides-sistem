"""Fábricas simples de inyección de dependencias (backend-architecture.md §6)."""
from apps.sacramentos.adapters.secondary.repositories import DjangoSacramentoRepository
from apps.sacramentos.application.use_cases.partida_use_cases import (
    AnularPartidaUseCase,
    EditarPartidaUseCase,
    RegistrarPartidaUseCase,
)
from apps.sacramentos.domain.tipos_sacramento import TipoSacramento


def get_registrar_partida_use_case(tipo: TipoSacramento) -> RegistrarPartidaUseCase:
    return RegistrarPartidaUseCase(DjangoSacramentoRepository(), tipo)


def get_editar_partida_use_case(tipo: TipoSacramento) -> EditarPartidaUseCase:
    return EditarPartidaUseCase(DjangoSacramentoRepository(), tipo)


def get_anular_partida_use_case(tipo: TipoSacramento) -> AnularPartidaUseCase:
    return AnularPartidaUseCase(DjangoSacramentoRepository(), tipo)


def get_pdf_generator():
    from apps.sacramentos.adapters.secondary.certificado_pdf import ReportLabCertificadoGenerator
    return ReportLabCertificadoGenerator()
