from apps.liturgia.adapters.secondary.repositories import DjangoEventoRepository
from apps.liturgia.application.use_cases import (
    CancelarEventoUseCase, ConsultarDisponibilidadUseCase, EditarEventoUseCase, ProgramarEventoUseCase,
    VerificarBloqueoUseCase,
)


def get_programar_evento():
    return ProgramarEventoUseCase(DjangoEventoRepository())


def get_editar_evento():
    return EditarEventoUseCase(DjangoEventoRepository())


def get_cancelar_evento():
    return CancelarEventoUseCase(DjangoEventoRepository())


def get_verificar_bloqueo():
    return VerificarBloqueoUseCase(DjangoEventoRepository())


def get_consultar_disponibilidad():
    return ConsultarDisponibilidadUseCase(DjangoEventoRepository())
