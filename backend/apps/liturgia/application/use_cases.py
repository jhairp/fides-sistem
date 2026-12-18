"""Casos de uso de eventos litúrgicos (sin Django)."""
from datetime import datetime, timezone
from typing import Optional

from apps.liturgia.domain.evento import (
    ChoqueHorarioError, Evento, EventoError, EventoNoEncontradoError, SinJurisdiccionEventoError,
    validar_tipo_ofrecido,
)
from apps.liturgia.ports.evento_repository_port import EventoRepositoryPort


class _BaseEventoUseCase:
    def __init__(self, repo: EventoRepositoryPort, reloj=lambda: datetime.now(timezone.utc)):
        self.repo = repo
        self.reloj = reloj

    @staticmethod
    def _verificar_jurisdiccion(capilla_id: str, capillas_usuario: Optional[set]):
        if capillas_usuario is not None and str(capilla_id) not in capillas_usuario:
            raise SinJurisdiccionEventoError("No tiene jurisdicción sobre la capilla indicada.")

    def _obtener(self, evento_id: str, capillas_usuario: Optional[set]) -> dict:
        actual = self.repo.obtener(evento_id)
        if not actual or (capillas_usuario is not None and str(actual['capilla_id']) not in capillas_usuario):
            raise EventoNoEncontradoError("Evento no encontrado.")
        return actual

    def _guardar(self, datos: dict, usuario, capillas_usuario, evento_id=None, tipo_anterior=None) -> str:
        self._verificar_jurisdiccion(datos['capilla_id'], capillas_usuario)
        tipo_id = datos.get('tipo_evento_capilla_id')
        oferta = self.repo.oferta_tipo(tipo_id) if tipo_id else None
        # Un tipo dado de baja ya no se puede elegir, pero los eventos que ya lo usan se pueden editar
        validar_tipo_ofrecido(oferta, datos['capilla_id'], exigir_activo=str(tipo_id) != str(tipo_anterior))
        datos = {**datos, 'titulo': datos.get('titulo') or oferta['nombre'],
                 'duracion_minutos': datos.get('duracion_minutos') or oferta['duracion_minutos']}
        evento = Evento(
            capilla_id=str(datos['capilla_id']), tipo_evento_capilla_id=str(tipo_id), titulo=datos['titulo'],
            inicio=datos['inicio'], duracion_minutos=int(datos['duracion_minutos']),
            estado=datos.get('estado') or 'PROGRAMADO', sacerdote_id=datos.get('sacerdote_id'),
        )
        evento.validar(self.reloj())
        if evento.estado != 'CANCELADO':
            choques = self.repo.cruces(evento.capilla_id, evento.sacerdote_id, evento.inicio, evento.fin, evento_id)
            if choques:
                raise ChoqueHorarioError("Choque de horario con: " + "; ".join(choques) + ".")
        return self.repo.guardar({**datos, 'fin': evento.fin}, usuario, evento_id)


class ProgramarEventoUseCase(_BaseEventoUseCase):
    def ejecutar(self, datos: dict, usuario, capillas_usuario: Optional[set]) -> str:
        return self._guardar({**datos, 'estado': 'PROGRAMADO'}, usuario, capillas_usuario)


class EditarEventoUseCase(_BaseEventoUseCase):
    def ejecutar(self, evento_id: str, cambios: dict, usuario, capillas_usuario: Optional[set]) -> str:
        actual = self._obtener(evento_id, capillas_usuario)
        if actual['estado'] == 'CANCELADO':
            raise EventoError("Un evento cancelado no se puede editar.")
        if cambios.get('estado') == 'CANCELADO':
            raise EventoError("Para cancelar use la opción Cancelar evento.")
        return self._guardar({**actual, **cambios}, usuario, capillas_usuario, evento_id,
                             tipo_anterior=actual['tipo_evento_capilla_id'])


class CancelarEventoUseCase(_BaseEventoUseCase):
    def ejecutar(self, evento_id: str, motivo: str, usuario, capillas_usuario: Optional[set]) -> str:
        actual = self._obtener(evento_id, capillas_usuario)
        if actual['estado'] != 'PROGRAMADO':
            raise EventoError("Solo se puede cancelar un evento programado.")
        obs = (actual.get('observaciones') or '').strip()
        nota = f"CANCELADO: {motivo.strip().upper()}" if motivo.strip() else 'CANCELADO'
        return self.repo.guardar(
            {**actual, 'estado': 'CANCELADO', 'observaciones': f"{obs}\n{nota}".strip()}, usuario, evento_id)
