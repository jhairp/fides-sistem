"""Casos de uso de eventos litúrgicos (sin Django)."""
from datetime import datetime, timezone
from typing import Optional

from apps.liturgia.domain.evento import (
    ChoqueHorarioError, Evento, EventoError, EventoNoEncontradoError, SinJurisdiccionEventoError,
    validar_misa, validar_tipo_ofrecido,
)
from apps.liturgia.domain.horarios import (
    espacios_libres, se_solapan, validar_en_horario, verificar_bloqueo_sin_eventos,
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

    def _guardar(self, datos: dict, usuario, capillas_usuario, evento_id=None, tipo_anterior=None,
                 validar_horario=True, validar_sacerdote=True, asignar=False, publico=False) -> str:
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
        # Los eventos ya registrados se pueden editar mientras no cambien de hora, duración, capilla o tipo
        if oferta['categoria'] == 'MISA' and (validar_horario or str(tipo_id) != str(tipo_anterior)):
            validar_misa(evento.inicio, evento.duracion_minutos)
        if (validar_sacerdote and evento.sacerdote_id
                and not self.repo.vinculo_sacerdote(evento.capilla_id, evento.sacerdote_id)):
            raise EventoError("El sacerdote no pertenece a la parroquia de esta capilla. "
                              "Agréguelo como padre invitado en Sacerdotes.")
        if validar_sacerdote and evento.sacerdote_id and not self.repo.sacerdote_activo(evento.sacerdote_id):
            raise EventoError("El sacerdote no está activo: solo puede figurar en los registros sacramentales.")
        if evento.estado != 'CANCELADO':
            if validar_horario:
                r = self.repo.restricciones(evento.capilla_id, evento.inicio, evento.fin)
                # El horario ocasional amplía la atención solo para el personal
                atencion = r['atencion'] + r['ocasional'] if r['atencion'] and not publico else r['atencion']
                validar_en_horario(evento.inicio, evento.fin, atencion, r['descansos'], r['bloqueos'])
            # Varias intenciones en la misma misa (mismo tipo y hora) no son choque
            grupo = (str(tipo_id), evento.inicio) if oferta.get('admite_varias') else None
            choques = self.repo.cruces(evento.capilla_id, evento.sacerdote_id, evento.inicio, evento.fin, evento_id, grupo)
            if choques:
                raise ChoqueHorarioError("Choque de horario con: " + "; ".join(choques) + ".")
            if asignar and not evento.sacerdote_id:
                # Va al rector (o párroco) de la capilla; si a esa hora celebra en otra, queda sin asignar
                datos['sacerdote_id'] = next(
                    (s for s in self.repo.celebrantes(evento.capilla_id)
                     if not self.repo.cruces(evento.capilla_id, s, evento.inicio, evento.fin, evento_id, grupo)), None)
        return self.repo.guardar({**datos, 'fin': evento.fin}, usuario, evento_id)


class ProgramarEventoUseCase(_BaseEventoUseCase):
    def ejecutar(self, datos: dict, usuario, capillas_usuario: Optional[set], publico: bool = False) -> str:
        """`publico` = lo solicita un feligrés: no puede usar los horarios ocasionales."""
        return self._guardar({**datos, 'estado': 'PROGRAMADO'}, usuario, capillas_usuario, asignar=True, publico=publico)


class EditarEventoUseCase(_BaseEventoUseCase):
    def ejecutar(self, evento_id: str, cambios: dict, usuario, capillas_usuario: Optional[set]) -> str:
        actual = self._obtener(evento_id, capillas_usuario)
        if actual['estado'] == 'CANCELADO':
            raise EventoError("Un evento cancelado no se puede editar.")
        if cambios.get('estado') == 'CANCELADO':
            raise EventoError("Para cancelar use la opción Cancelar evento.")
        nuevo = {**actual, **cambios}
        # Los horarios solo se revalidan si cambia cuándo o dónde es el evento
        movido = any(str(nuevo.get(k)) != str(actual.get(k)) for k in ('inicio', 'duracion_minutos', 'capilla_id'))
        # El sacerdote ya asignado se conserva aunque después se lo haya quitado de la parroquia
        otro = any(str(nuevo.get(k)) != str(actual.get(k)) for k in ('sacerdote_id', 'capilla_id'))
        return self._guardar(nuevo, usuario, capillas_usuario, evento_id,
                             tipo_anterior=actual['tipo_evento_capilla_id'], validar_horario=movido, validar_sacerdote=otro)


class CancelarEventoUseCase(_BaseEventoUseCase):
    def ejecutar(self, evento_id: str, motivo: str, usuario, capillas_usuario: Optional[set]) -> str:
        actual = self._obtener(evento_id, capillas_usuario)
        if actual['estado'] != 'PROGRAMADO':
            raise EventoError("Solo se puede cancelar un evento programado.")
        obs = (actual.get('observaciones') or '').strip()
        nota = f"CANCELADO: {motivo.strip().upper()}" if motivo.strip() else 'CANCELADO'
        return self.repo.guardar(
            {**actual, 'estado': 'CANCELADO', 'observaciones': f"{obs}\n{nota}".strip()}, usuario, evento_id)


class VerificarBloqueoUseCase:
    """Antes de crear o cambiar un bloqueo: jurisdicción y que no haya eventos programados en el rango."""

    def __init__(self, repo: EventoRepositoryPort):
        self.repo = repo

    def ejecutar(self, capilla_id: Optional[str], inicio, fin, capillas_usuario: Optional[set],
                 capilla_nombre: Optional[str] = None) -> None:
        if capillas_usuario is not None:
            if not capilla_id:
                raise SinJurisdiccionEventoError("Solo la administración puede bloquear toda la parroquia.")
            if str(capilla_id) not in capillas_usuario:
                raise SinJurisdiccionEventoError("No tiene jurisdicción sobre la capilla indicada.")
        if fin <= inicio:
            raise EventoError("El fin del bloqueo debe ser posterior al inicio.")
        verificar_bloqueo_sin_eventos(self.repo.eventos_en_rango(capilla_id, inicio, fin), capilla_nombre)


class ConsultarDisponibilidadUseCase:
    """Espacios libres = atención − descansos − bloqueos − eventos exclusivos − misas fijas."""

    def __init__(self, repo: EventoRepositoryPort):
        self.repo = repo

    def ejecutar(self, capilla_id: str, inicio, fin) -> dict:
        r = self.repo.restricciones(capilla_id, inicio, fin)
        # Las misas fijas que caen en un bloqueo (ej. feriado) no se celebran
        misas = [m for m in self.repo.misas_fijas(capilla_id, inicio, fin)
                 if not any(se_solapan(m['inicio'], m['fin'], b['inicio'], b['fin']) for b in r['bloqueos'])]
        ocupados = self.repo.ocupados_exclusivos(capilla_id, inicio, fin) + [(m['inicio'], m['fin']) for m in misas]
        libres = espacios_libres(r['atencion'], r['descansos'], r['bloqueos'], ocupados)
        return {'configurado': r['configurado'], 'libres': [{'inicio': i, 'fin': f} for i, f in libres],
                'misas': misas, 'bloqueos': r['bloqueos'], 'descansos': [{'inicio': i, 'fin': f} for i, f in r['descansos']]}
