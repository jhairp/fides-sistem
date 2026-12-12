"""Fábricas simples de inyección de dependencias (backend-architecture.md §6)."""
from apps.sacramentos.adapters.secondary.repositories import DjangoSacramentoRepository
from apps.sacramentos.application.use_cases.partida_use_cases import (
    AnularPartidaUseCase,
    ReactivarPartidaUseCase,
    EditarPartidaUseCase,
    RegistrarPartidaUseCase,
)
from apps.sacramentos.application.use_cases.nota_marginal_use_cases import (
    RegistrarMatrimonioConNotasUseCase,
    RegistrarNotaMarginalUseCase,
)
from apps.sacramentos.domain.tipos_sacramento import MATRIMONIO, TipoSacramento


def get_registrar_partida_use_case(tipo: TipoSacramento):
    repo = DjangoSacramentoRepository()
    registrar = RegistrarPartidaUseCase(repo, tipo)
    if tipo == MATRIMONIO:
        return RegistrarMatrimonioConNotasUseCase(registrar, RegistrarNotaMarginalUseCase(repo))
    return registrar


def get_registrar_nota_marginal_use_case() -> RegistrarNotaMarginalUseCase:
    return RegistrarNotaMarginalUseCase(DjangoSacramentoRepository())


def get_editar_partida_use_case(tipo: TipoSacramento) -> EditarPartidaUseCase:
    return EditarPartidaUseCase(DjangoSacramentoRepository(), tipo)


def get_anular_partida_use_case(tipo: TipoSacramento) -> AnularPartidaUseCase:
    return AnularPartidaUseCase(DjangoSacramentoRepository(), tipo)


def get_reactivar_partida_use_case(tipo: TipoSacramento) -> ReactivarPartidaUseCase:
    return ReactivarPartidaUseCase(DjangoSacramentoRepository(), tipo)


def get_pdf_generator():
    from apps.sacramentos.adapters.secondary.certificado_pdf import ReportLabCertificadoGenerator
    return ReportLabCertificadoGenerator()
