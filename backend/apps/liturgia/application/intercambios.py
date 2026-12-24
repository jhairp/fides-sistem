"""Casos de uso del intercambio de eventos entre sacerdotes (sin Django). La transacción la abre la vista."""
from datetime import datetime, timezone

from apps.liturgia.domain.evento import EventoNoEncontradoError
from apps.liturgia.domain.intercambios import (
    IntercambioError, sigue_vigente, validar_destino, validar_evento_intercambiable,
)
from apps.liturgia.ports.intercambio_ports import IntercambioRepositoryPort


class _Base:
    def __init__(self, repo: IntercambioRepositoryPort, reloj=lambda: datetime.now(timezone.utc)):
        self.repo = repo
        self.reloj = reloj

    def _evento_propio(self, evento_id, sacerdote_id) -> dict:
        ev = self.repo.evento(evento_id)
        if not ev or not sacerdote_id or str(ev['sacerdote_id']) != str(sacerdote_id):
            raise EventoNoEncontradoError("Evento no encontrado entre los suyos.")
        return ev

    def _destino(self, evento_id, destino_id):
        return next((d for d in self.repo.destinos(evento_id) if d['id'] == str(destino_id)), None)

    def _pedido(self, intercambio_id, quien: str, sacerdote_id) -> dict:
        """El pedido vigente, si `sacerdote_id` es su `quien` ('solicitante_id' o 'destino_id')."""
        i = self.repo.intercambio(intercambio_id)
        if not i or not sacerdote_id or str(i[quien]) != str(sacerdote_id):
            raise EventoNoEncontradoError("Pedido de intercambio no encontrado.")
        ev = self.repo.evento(i['evento_id'])
        # Se relee con el evento ya bloqueado: otra respuesta pudo llegar antes
        i = self.repo.intercambio(intercambio_id)
        if not sigue_vigente(i, ev, self.reloj()):
            raise IntercambioError("Este pedido ya no está pendiente.")
        return i


class SolicitarIntercambioUseCase(_Base):
    def ejecutar(self, evento_id: str, sacerdote_id: str, destino_id: str, mensaje: str) -> str:
        ev = self._evento_propio(evento_id, sacerdote_id)
        validar_evento_intercambiable(ev, self.reloj())
        previo = self.repo.pendiente(evento_id)
        if previo:
            if sigue_vigente(previo, ev, self.reloj()):
                raise IntercambioError("Ya hay un pedido esperando respuesta: retírelo antes de pedírselo a otro.")
            self.repo.cambiar_estado(previo['id'], 'RETIRADO')
        validar_destino(self._destino(evento_id, destino_id))
        return self.repo.crear(evento_id, sacerdote_id, destino_id, mensaje)


class ResponderIntercambioUseCase(_Base):
    def ejecutar(self, intercambio_id: str, sacerdote_id: str, aceptar: bool) -> None:
        i = self._pedido(intercambio_id, 'destino_id', sacerdote_id)
        if aceptar:
            validar_destino(self._destino(i['evento_id'], sacerdote_id))
            self.repo.asignar(i['evento_id'], sacerdote_id)
        self.repo.cambiar_estado(i['id'], 'ACEPTADO' if aceptar else 'RECHAZADO')


class RetirarIntercambioUseCase(_Base):
    def ejecutar(self, intercambio_id: str, sacerdote_id: str) -> None:
        self.repo.cambiar_estado(self._pedido(intercambio_id, 'solicitante_id', sacerdote_id)['id'], 'RETIRADO')
