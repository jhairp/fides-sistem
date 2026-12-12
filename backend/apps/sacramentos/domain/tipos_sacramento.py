"""Configuración de cada tipo de partida que se escribe con los casos de uso comunes (Python puro)."""
from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class TipoSacramento:
    codigo: str                    # tipo_sacramento del libro
    nombre: str                    # para mensajes: "partida de <nombre>"
    roles: Dict[str, str]          # rol en la partida -> tipo_persona con que se crea
    obligatorios: Tuple[str, ...]  # roles que deben venir
    campos: Tuple[str, ...]        # campos propios del detalle (además de los roles)


BAUTISMO = TipoSacramento(
    codigo='BAUTISMO',
    nombre='bautismo',
    roles={'bautizado': 'FIEL', 'padre': 'PADRE_MADRE', 'madre': 'PADRE_MADRE',
           'padrino': 'PADRINO_MADRINA', 'madrina': 'PADRINO_MADRINA'},
    obligatorios=('bautizado',),
    campos=('hijo_legitimo',),
)

MATRIMONIO = TipoSacramento(
    codigo='MATRIMONIO',
    nombre='matrimonio',
    roles={'novio': 'FIEL', 'novia': 'FIEL', 'padrino': 'PADRINO_MADRINA', 'madrina': 'PADRINO_MADRINA',
           'testigo_1': 'TESTIGO', 'testigo_2': 'TESTIGO'},
    obligatorios=('novio', 'novia'),
    campos=('reg_civil_oficialia', 'reg_civil_libro', 'reg_civil_partida', 'reg_civil_fecha'),
)
