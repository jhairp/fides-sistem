from apps.contabilidad.adapters.secondary.repositories import DjangoContabilidadRepository, NotificadorContableDjango
from apps.contabilidad.application.use_cases import (
    AnularMovimientoUseCase, CerrarMesUseCase, IngresoDeCertificadoUseCase, ReabrirMesUseCase, RegistrarMovimientoUseCase,
)


def get_registrar_movimiento():
    return RegistrarMovimientoUseCase(DjangoContabilidadRepository())


def get_anular_movimiento():
    return AnularMovimientoUseCase(DjangoContabilidadRepository())


def get_cerrar_mes():
    return CerrarMesUseCase(DjangoContabilidadRepository())


def get_reabrir_mes():
    return ReabrirMesUseCase(DjangoContabilidadRepository())


def get_notificador_contable():
    return NotificadorContableDjango()


def get_ingreso_de_certificado():
    return IngresoDeCertificadoUseCase(DjangoContabilidadRepository())
