from apps.liturgia.adapters.secondary.repositories import DjangoEventoRepository
from apps.liturgia.application.use_cases import CancelarEventoUseCase, EditarEventoUseCase, ProgramarEventoUseCase


def get_programar_evento():
    return ProgramarEventoUseCase(DjangoEventoRepository())


def get_editar_evento():
    return EditarEventoUseCase(DjangoEventoRepository())


def get_cancelar_evento():
    return CancelarEventoUseCase(DjangoEventoRepository())
