from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal
from typing import Optional


class ContabilidadRepositoryPort(ABC):
    @abstractmethod
    def cuenta(self, cuenta_id=None, codigo: str = '') -> Optional[dict]:
        """{id, codigo, tipo, estado} por id o por código."""

    @abstractmethod
    def mes_cerrado(self, capilla_id, fecha: date) -> bool:
        ...

    @abstractmethod
    def crear_movimiento(self, datos: dict) -> str:
        ...

    @abstractmethod
    def movimiento(self, movimiento_id, bloquear: bool = False) -> Optional[dict]:
        """{id, capilla_id, fecha, estado, origen}"""

    @abstractmethod
    def anular_movimiento(self, movimiento_id, motivo: str, usuario) -> None:
        ...

    @abstractmethod
    def ingreso_de_reserva(self, reserva_id) -> Optional[dict]:
        """El movimiento VALIDO del ingreso de una reserva, si existe."""

    @abstractmethod
    def datos_reserva(self, reserva_id) -> dict:
        """{capilla_id, monto_total, fecha (último pago válido), cuenta_id, codigo_tipo, recibos, detalle, usuario,
        motivo_anulacion (del último pago anulado)}"""

    @abstractmethod
    def ingreso_de_impresion(self, impresion_id) -> Optional[dict]:
        """El movimiento VALIDO del ingreso de un certificado impreso, si existe."""

    @abstractmethod
    def datos_impresion(self, impresion_id) -> dict:
        """{capilla_id, monto, fecha, cuenta_id, detalle (tipo de certificado y nombre), glosa, recibo, usuario}"""

    @abstractmethod
    def cierre(self, capilla_id, anio: int, mes: int, bloquear: bool = False) -> Optional[dict]:
        """{id, estado}"""

    @abstractmethod
    def totales(self, capilla_id, desde: date, hasta: date) -> tuple[Decimal, Decimal]:
        """(ingresos, egresos) válidos en el rango."""

    @abstractmethod
    def saldo_antes(self, capilla_id, fecha: date) -> Decimal:
        ...

    @abstractmethod
    def guardar_cierre(self, datos: dict, cierre_id=None) -> str:
        ...
