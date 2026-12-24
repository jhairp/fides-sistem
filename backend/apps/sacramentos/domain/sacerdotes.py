"""Reglas de los sacerdotes de una parroquia (Python puro)."""
import re
from typing import Optional

from apps.sacramentos.domain.exceptions import DatosInvalidosError

PROPIO = 'PROPIO'
INVITADO = 'INVITADO'


def nombre_comparable(nombre: str) -> str:
    """Nombre completo sin el título ("P. JUAN PEREZ" = "JUAN PEREZ"), para no registrar dos veces al mismo sacerdote."""
    return re.sub(r'^(P\.|PADRE |PBRO\.?|MONS\.?)\s*', '', ' '.join((nombre or '').upper().split()))


def validar_vinculo(vinculo: Optional[str], admite_invitado: bool = True) -> None:
    """`vinculo` del sacerdote con la parroquia (None = no está enlazado)."""
    if vinculo is None:
        raise DatosInvalidosError(
            "El sacerdote no pertenece a la parroquia de esta capilla. Agréguelo como padre invitado en Parroquias.")
    if vinculo == INVITADO and not admite_invitado:
        raise DatosInvalidosError("Un padre invitado puede celebrar, pero no certificar ni autorizar notas.")
