"""Casos de uso contables (sin Django). capillas_usuario: None = sin restricción; si no, ids (str) de su jurisdicción."""
from datetime import date
from decimal import Decimal
from typing import Callable, Optional

from apps.contabilidad.domain.contabilidad import (
    CUENTA_INGRESO_POR_DEFECTO, ContabilidadError, MesCerradoError, MovimientoNoEncontradoError, rango_mes,
    validar_anulacion, validar_cierre, validar_movimiento,
)
from apps.contabilidad.ports.repositorio import ContabilidadRepositoryPort


def _alcanza(capilla_id, capillas_usuario: Optional[set]) -> bool:
    return capillas_usuario is None or str(capilla_id) in capillas_usuario


class _Base:
    def __init__(self, repo: ContabilidadRepositoryPort, hoy: Callable[[], date] = date.today):
        self.repo = repo
        self.hoy = hoy


class RegistrarMovimientoUseCase(_Base):
    """Ingreso o egreso manual (el tipo sale de la cuenta)."""

    def ejecutar(self, datos: dict, usuario, capillas_usuario: Optional[set]) -> str:
        if not _alcanza(datos['capilla_id'], capillas_usuario):
            raise MovimientoNoEncontradoError("La capilla está fuera de su jurisdicción.")
        cuenta = self.repo.cuenta(datos.get('cuenta_id'))
        monto = Decimal(datos.get('monto') or 0)
        validar_movimiento(monto, cuenta, datos['fecha'], self.hoy(), self.repo.mes_cerrado(datos['capilla_id'], datos['fecha']))
        return self.repo.crear_movimiento({**datos, 'monto': monto, 'tipo': cuenta['tipo'], 'origen': 'MANUAL',
                                           'registrado_por': usuario})


class AnularMovimientoUseCase(_Base):
    def ejecutar(self, movimiento_id, motivo: str, usuario, capillas_usuario: Optional[set]) -> None:
        m = self.repo.movimiento(movimiento_id, bloquear=True)
        if not m or not _alcanza(m['capilla_id'], capillas_usuario):
            raise MovimientoNoEncontradoError("Movimiento no encontrado.")
        validar_anulacion(m['estado'], motivo, m['origen'], self.repo.mes_cerrado(m['capilla_id'], m['fecha']))
        self.repo.anular_movimiento(movimiento_id, motivo.strip(), usuario)


class CerrarMesUseCase(_Base):
    """Congela el mes: guarda totales y saldos; después no admite movimientos ni anulaciones en esas fechas."""

    def ejecutar(self, capilla_id, anio: int, mes: int, usuario, capillas_usuario: Optional[set]) -> str:
        if not _alcanza(capilla_id, capillas_usuario):
            raise MovimientoNoEncontradoError("La capilla está fuera de su jurisdicción.")
        inicio, fin = rango_mes(anio, mes)
        previo = self.repo.cierre(capilla_id, anio, mes, bloquear=True)
        validar_cierre(inicio, self.hoy(), bool(previo and previo['estado'] == 'CERRADO'))
        ingresos, egresos = self.repo.totales(capilla_id, inicio, fin)
        saldo_anterior = self.repo.saldo_antes(capilla_id, inicio)
        return self.repo.guardar_cierre({
            'capilla_id': capilla_id, 'anio': anio, 'mes': mes, 'total_ingresos': ingresos, 'total_egresos': egresos,
            'saldo_anterior': saldo_anterior, 'saldo_final': saldo_anterior + ingresos - egresos,
            'estado': 'CERRADO', 'usuario': usuario,
        }, previo['id'] if previo else None)


class ReabrirMesUseCase(_Base):
    def ejecutar(self, capilla_id, anio: int, mes: int, usuario) -> str:
        previo = self.repo.cierre(capilla_id, anio, mes, bloquear=True)
        if not previo or previo['estado'] != 'CERRADO':
            raise ContabilidadError("El mes no está cerrado.")
        return self.repo.guardar_cierre({'estado': 'REABIERTO', 'usuario': usuario}, previo['id'])


class IngresoDeReservaUseCase(_Base):
    """
    Una reserva quedó PAGADA: un ingreso por su monto total, con la fecha del último pago y la cuenta de su tipo
    de evento. Idempotente: si ya tiene su ingreso válido no hace nada.
    """

    def registrar(self, reserva_id) -> Optional[str]:
        if self.repo.ingreso_de_reserva(reserva_id):
            return None
        d = self.repo.datos_reserva(reserva_id)
        if d['monto_total'] <= 0:
            return None
        if self.repo.mes_cerrado(d['capilla_id'], d['fecha']):
            raise MesCerradoError(f"El mes {d['fecha'].month:02d}/{d['fecha'].year} está cerrado: no se puede registrar el ingreso.")
        cuenta = self.repo.cuenta(d['cuenta_id']) if d['cuenta_id'] else None
        if not cuenta or cuenta['estado'] != 'ACTIVA':
            cuenta = self.repo.cuenta(codigo=CUENTA_INGRESO_POR_DEFECTO)
        return self.repo.crear_movimiento({
            'capilla_id': d['capilla_id'], 'cuenta_id': cuenta['id'], 'tipo': 'INGRESO', 'fecha': d['fecha'],
            'monto': d['monto_total'], 'detalle': d['detalle'], 'glosa': '', 'nro_comprobante': d['recibos'],
            'origen': 'RESERVA', 'reserva_id': reserva_id, 'registrado_por': d['usuario'],
        })

    def anular(self, reserva_id) -> None:
        m = self.repo.ingreso_de_reserva(reserva_id)
        if not m:
            return
        if self.repo.mes_cerrado(m['capilla_id'], m['fecha']):
            raise MesCerradoError("El ingreso de esta reserva está en un mes cerrado: no se puede anular el pago.")
        d = self.repo.datos_reserva(reserva_id)
        self.repo.anular_movimiento(m['id'], f"PAGO ANULADO: {d['motivo_anulacion']}"[:200], d['usuario_anulacion'])


class IngresoDeCertificadoUseCase(_Base):
    """
    Se imprimió un certificado con su Nº de recibo: un ingreso por el precio cobrado, con la cuenta del precio
    del certificado en la capilla. Idempotente; un certificado gratuito (precio 0) no genera ingreso.
    """

    def registrar(self, impresion_id) -> Optional[str]:
        if self.repo.ingreso_de_impresion(impresion_id):
            return None
        d = self.repo.datos_impresion(impresion_id)
        if d['monto'] <= 0:
            return None
        if self.repo.mes_cerrado(d['capilla_id'], d['fecha']):
            raise MesCerradoError(f"El mes {d['fecha'].month:02d}/{d['fecha'].year} está cerrado en contabilidad: "
                                  "no se puede registrar el ingreso del certificado.")
        cuenta = self.repo.cuenta(d['cuenta_id']) if d['cuenta_id'] else None
        if not cuenta or cuenta['estado'] != 'ACTIVA':
            cuenta = self.repo.cuenta(codigo=CUENTA_INGRESO_POR_DEFECTO)
        return self.repo.crear_movimiento({
            'capilla_id': d['capilla_id'], 'cuenta_id': cuenta['id'], 'tipo': 'INGRESO', 'fecha': d['fecha'],
            'monto': d['monto'], 'detalle': d['detalle'], 'glosa': d['glosa'], 'nro_comprobante': d['recibo'],
            'origen': 'CERTIFICADO', 'impresion_certificado_id': impresion_id, 'registrado_por': d['usuario'],
        })
