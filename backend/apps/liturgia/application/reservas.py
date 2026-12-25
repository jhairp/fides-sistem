"""Casos de uso de reservas y pagos (sin Django). La transacción la abre el adaptador primario."""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from apps.liturgia.domain.reservas import (
    EspacioOcupadoError, ReservaError, ReservaNoEncontradaError, estado_por_pagos, monto_total, validar_anulacion,
    validar_pago,
)
from apps.liturgia.ports.reserva_ports import NotificadorContablePort, ReservaRepositoryPort


def _alcanza(capilla_id: str, capillas_usuario: Optional[set]) -> bool:
    return capillas_usuario is None or str(capilla_id) in capillas_usuario


class _Base:
    def __init__(self, repo: ReservaRepositoryPort):
        self.repo = repo

    def _reserva(self, reserva_id, capillas_usuario, propietario_id=None, bloquear=False) -> dict:
        """`propietario_id` (feligrés) = solo sus reservas; si no, por jurisdicción."""
        r = self.repo.reserva(reserva_id, bloquear=bloquear)
        visible = r and (str(r['usuario_id']) == str(propietario_id) if propietario_id is not None
                         else _alcanza(r['capilla_id'], capillas_usuario))
        if not visible:
            raise ReservaNoEncontradaError("Reserva no encontrada.")
        return r


class CrearReservaUseCase(_Base):
    """
    Reserva sobre un evento existente o sobre un horario (capilla + tipo + inicio): las misas que admiten varias
    intenciones suman la reserva al evento de esa hora; si no, se programa un evento nuevo. Queda SOLICITADA.
    """

    def __init__(self, repo: ReservaRepositoryPort, programar_evento, reloj=lambda: datetime.now(timezone.utc)):
        super().__init__(repo)
        self.programar_evento = programar_evento
        self.reloj = reloj

    def ejecutar(self, datos: dict, usuario, capillas_usuario: Optional[set], es_feligres: bool) -> str:
        creo_evento = False
        evento_id = datos.get('evento_id')
        if not evento_id:
            if es_feligres and datos['inicio'] <= self.reloj():
                raise ReservaError("Elija un horario futuro.")
            existente = self.repo.buscar_evento(datos['capilla_id'], datos['tipo_evento_capilla_id'], datos['inicio'])
            if existente and self.repo.evento(existente)['admite_varias']:
                evento_id = existente
            else:
                datos_evento = {k: datos.get(k) for k in ('capilla_id', 'tipo_evento_capilla_id', 'inicio', 'duracion_minutos',
                                                          'sacerdote_id', 'titulo')}
                # El feligrés no tiene jurisdicción: puede solicitar en cualquier capilla activa que ofrezca el tipo
                evento_id = self.programar_evento.ejecutar(datos_evento, usuario, None if es_feligres else capillas_usuario,
                                                          publico=es_feligres)
                creo_evento = True
        ev = self.repo.evento(evento_id)
        if not ev or (not es_feligres and not _alcanza(ev['capilla_id'], capillas_usuario)):
            raise ReservaNoEncontradaError("Evento no encontrado.")
        if ev['estado'] != 'PROGRAMADO':
            raise ReservaError("Solo se reserva en eventos programados.")
        if es_feligres and ev['inicio'] <= self.reloj():
            raise ReservaError("El evento ya pasó.")
        total = monto_total(self.repo.precio_unitario(evento_id), int(datos.get('cantidad') or 1))
        return self.repo.crear({
            **{k: datos.get(k) for k in ('solicitante_nombre', 'solicitante_telefono', 'intencion', 'persona_id', 'origen',
                                         'observaciones', 'usuario_id')},
            'evento_id': evento_id, 'tipo_evento_capilla_id': ev['tipo_evento_capilla_id'],
            'cantidad': int(datos.get('cantidad') or 1), 'monto_total': total, 'creo_evento': creo_evento,
            # Sin monto no hay nada que pagar
            'estado': 'PAGADA' if total == 0 else 'SOLICITADA',
        }, usuario)


class RegistrarPagoUseCase(_Base):
    def __init__(self, repo: ReservaRepositoryPort, notificador: NotificadorContablePort):
        super().__init__(repo)
        self.notificador = notificador

    def ejecutar(self, reserva_id: str, datos: dict, usuario, capillas_usuario: Optional[set]) -> str:
        r = self._reserva(reserva_id, capillas_usuario, bloquear=True)
        monto = Decimal(datos.get('monto') or 0)
        validar_pago(monto, datos.get('metodo'), r['monto_total'] - r['pagado'], r['estado'])
        # Una solicitud exclusiva solo aparta el horario al pagar: si otra ya lo pagó, no se puede
        if r['estado'] == 'SOLICITADA' and not r['admite_varias'] and self.repo.otro_pagado_en_horario(reserva_id):
            raise EspacioOcupadoError("Ese horario ya está pagado por otra reserva; reprograme esta solicitud.")
        pago_id = self.repo.registrar_pago(reserva_id, {**datos, 'monto': monto}, usuario)
        nuevo = estado_por_pagos(r['monto_total'], r['pagado'] + monto)
        self.repo.cambiar_estado(reserva_id, nuevo)
        if nuevo == 'PAGADA' and r['estado'] != 'PAGADA':
            self.notificador.reserva_pagada(str(reserva_id))
        return pago_id


class AnularPagoUseCase(_Base):
    def __init__(self, repo: ReservaRepositoryPort, notificador: NotificadorContablePort):
        super().__init__(repo)
        self.notificador = notificador

    def ejecutar(self, pago_id: str, motivo: str, usuario, capillas_usuario: Optional[set]) -> None:
        p = self.repo.pago(pago_id, bloquear=True)
        if not p or not _alcanza(p['capilla_id'], capillas_usuario):
            raise ReservaNoEncontradaError("Pago no encontrado.")
        validar_anulacion(p['estado'], motivo)
        r = self._reserva(p['reserva_id'], capillas_usuario, bloquear=True)
        self.repo.anular_pago(pago_id, motivo.strip(), usuario)
        nuevo = estado_por_pagos(r['monto_total'], r['pagado'] - p['monto'])
        self.repo.cambiar_estado(r['id'], nuevo)
        if r['estado'] == 'PAGADA' and nuevo != 'PAGADA':
            self.notificador.reserva_deja_de_estar_pagada(str(r['id']))


class CancelarReservaUseCase(_Base):
    def ejecutar(self, reserva_id: str, motivo: str, capillas_usuario: Optional[set], propietario_id=None) -> None:
        r = self._reserva(reserva_id, capillas_usuario, propietario_id, bloquear=True)
        if r['estado'] == 'CANCELADA':
            raise ReservaError("La reserva ya está cancelada.")
        if r['pagado'] > 0:
            raise ReservaError("La reserva tiene pagos: anúlelos antes de cancelarla.")
        self.repo.cambiar_estado(r['id'], 'CANCELADA')
        if r['creo_evento'] and self.repo.reservas_vivas_del_evento(r['evento_id'], r['id']) == 0:
            self.repo.cancelar_evento(r['evento_id'], motivo or 'SOLICITUD CANCELADA')
