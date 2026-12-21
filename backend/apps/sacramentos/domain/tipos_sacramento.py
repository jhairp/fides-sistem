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
    titulares: Tuple[str, ...] = ()  # roles cuyo CI no puede repetirse en otra partida del mismo sacramento
    capillas: Tuple[str, ...] = ()   # campos FK a capilla (lugar de bautismo), se guardan como id


BAUTISMO = TipoSacramento(
    codigo='BAUTISMO',
    nombre='bautismo',
    roles={'bautizado': 'FIEL', 'padre': 'PADRE_MADRE', 'madre': 'PADRE_MADRE',
           'padrino': 'PADRINO_MADRINA', 'madrina': 'PADRINO_MADRINA'},
    obligatorios=('bautizado',),
    campos=('hijo_legitimo',),
    titulares=('bautizado',),
)

MATRIMONIO = TipoSacramento(
    codigo='MATRIMONIO',
    nombre='matrimonio',
    roles={'novio': 'FIEL', 'novia': 'FIEL', 'padrino': 'PADRINO_MADRINA', 'madrina': 'PADRINO_MADRINA',
           'testigo_1': 'TESTIGO', 'testigo_2': 'TESTIGO',
           'padre_novio': 'PADRE_MADRE', 'madre_novio': 'PADRE_MADRE',
           'padre_novia': 'PADRE_MADRE', 'madre_novia': 'PADRE_MADRE'},
    obligatorios=('novio', 'novia'),
    campos=('reg_civil_oficialia', 'reg_civil_libro', 'reg_civil_partida', 'reg_civil_fecha', 'reg_civil_lugar'),
    titulares=('novio', 'novia'),
    capillas=('capilla_bautismo_novio', 'capilla_bautismo_novia'),
)

# Primera comunión y confirmación comparten estructura: titular, padres, padrinos y lugar de bautismo
COMUNION = TipoSacramento(
    codigo='COMUNION',
    nombre='primera comunión',
    roles={'comulgante': 'FIEL', 'padre': 'PADRE_MADRE', 'madre': 'PADRE_MADRE',
           'padrino': 'PADRINO_MADRINA', 'madrina': 'PADRINO_MADRINA'},
    obligatorios=('comulgante',),
    campos=(),
    titulares=('comulgante',),
    capillas=('capilla_bautismo',),
)

CONFIRMACION = TipoSacramento(
    codigo='CONFIRMACION',
    nombre='confirmación',
    roles={'confirmado': 'FIEL', 'padre': 'PADRE_MADRE', 'madre': 'PADRE_MADRE',
           'padrino': 'PADRINO_MADRINA', 'madrina': 'PADRINO_MADRINA'},
    obligatorios=('confirmado',),
    campos=(),
    titulares=('confirmado',),
    capillas=('capilla_bautismo',),
)

# Motivos válidos al editar una partida (se exige uno; queda en la auditoría)
MOTIVOS_EDICION = {
    'ERROR_DIGITACION': 'Datos incorrectos al subirlo al sistema',
    'CORRECCION_ARZOBISPADO': 'Datos corregidos del libro con permiso del Arzobispado',
    'ACTUALIZACION': 'Actualización (datos registrados recientemente)',
}
