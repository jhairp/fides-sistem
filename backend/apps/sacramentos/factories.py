"""Fábricas simples de inyección de dependencias (backend-architecture.md §6)."""
from apps.sacramentos.adapters.secondary.repositories import DjangoSacramentoRepository
from apps.sacramentos.application.use_cases.bautismo_use_cases import (
    AnularBautismoUseCase,
    EditarBautismoUseCase,
    RegistrarBautismoUseCase,
)


def get_registrar_bautismo_use_case() -> RegistrarBautismoUseCase:
    return RegistrarBautismoUseCase(DjangoSacramentoRepository())


def get_editar_bautismo_use_case() -> EditarBautismoUseCase:
    return EditarBautismoUseCase(DjangoSacramentoRepository())


def get_anular_bautismo_use_case() -> AnularBautismoUseCase:
    return AnularBautismoUseCase(DjangoSacramentoRepository())


def get_pdf_generator():
    from apps.sacramentos.adapters.secondary.certificado_pdf import ReportLabCertificadoGenerator
    return ReportLabCertificadoGenerator()
