from apps.contabilidad.factories import get_notificador_contable
from apps.liturgia.adapters.secondary.repositories import DjangoEventoRepository, DjangoReservaRepository
from apps.liturgia.adapters.secondary.intercambios import DjangoIntercambioRepository
from apps.liturgia.application.intercambios import (
    ResponderIntercambioUseCase, RetirarIntercambioUseCase, SolicitarIntercambioUseCase,
)
from apps.liturgia.application.reservas import (
    AnularPagoUseCase, CancelarReservaUseCase, CrearReservaUseCase, RegistrarPagoUseCase,
)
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


def get_solicitar_intercambio():
    return SolicitarIntercambioUseCase(DjangoIntercambioRepository())


def get_responder_intercambio():
    return ResponderIntercambioUseCase(DjangoIntercambioRepository())


def get_retirar_intercambio():
    return RetirarIntercambioUseCase(DjangoIntercambioRepository())


def get_crear_reserva():
    return CrearReservaUseCase(DjangoReservaRepository(), get_programar_evento())


def get_registrar_pago():
    return RegistrarPagoUseCase(DjangoReservaRepository(), get_notificador_contable())


def get_anular_pago():
    return AnularPagoUseCase(DjangoReservaRepository(), get_notificador_contable())


def get_cancelar_reserva():
    return CancelarReservaUseCase(DjangoReservaRepository())
