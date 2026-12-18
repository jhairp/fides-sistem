"""
Lectura del libro diario en Excel del Santuario (Python puro, sin Django): normaliza el DETALLE (sin tildes, con
corrección de tipeos), interpreta fechas, montos y la hora de la GLOSA, y clasifica cada fila en evento (misa,
bautismo, matrimonio), ingreso simple o egreso.
"""
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from typing import Optional

FUENTE = 'LIBRO_DIARIO_2026'
NOTA_HORA_ESTIMADA = 'HORA ESTIMADA (IMPORTACIÓN)'

# Tipeos vistos en el libro -> detalle canónico (ya normalizado)
TIPEOS = {
    'mida de difunto': 'misa de difunto', 'misa dedifunto': 'misa de difunto', 'misa difunto': 'misa de difunto',
    'misa de difuntos': 'misa de difunto',
    'nisa de preste': 'misa de preste', 'misa depreste': 'misa de preste', 'misa de prestes': 'misa de preste',
    'misa de prestes mayores': 'misa de preste',
    'misa de fiiesta': 'misa de fiesta', 'misa de fiestas': 'misa de fiesta',
    'certifucado de bautizo': 'certificado de bautizo', 'certificado de bautzo': 'certificado de bautizo',
    'certificadi de bautizo': 'certificado de bautizo', 'certificado de bautismo': 'certificado de bautizo',
    'bautismo': 'bautismos', 'bautizo': 'bautismos', 'bautizos': 'bautismos',
    'matrimonio': 'matrimonios', 'alcancia': 'alcancias', 'colecta': 'colectas', 'bendicion': 'bendiciones',
    'exequia': 'exequias',
}
# Detalle canónico -> código del tipo de evento (crea celebración + reserva pagada)
EVENTOS = {
    'misa de difunto': 'MISA_DIFUNTO', 'misa de salud': 'MISA_SALUD', 'misa de fiesta': 'MISA_FIESTA',
    'misa de preste': 'MISA_PRESTES_MAYORES', 'bautismos': 'BAUTISMO', 'matrimonios': 'MATRIMONIO',
}
ENCABEZADOS = {'detalle', 'ingreso', 'fecha', 'gastos'}


def normalizar(texto) -> str:
    """minúsculas, sin tildes ni signos sueltos, espacios simples y tipeos corregidos."""
    t = unicodedata.normalize('NFKD', str(texto or '')).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'[^a-z0-9 .-]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip(' .-')
    return TIPEOS.get(t, t)


def monto(valor) -> Optional[Decimal]:
    """Número de la celda. Excel a veces formatea un monto como fecha (120 -> 29/04/1900) o duración."""
    if valor is None or valor == '':
        return None
    if isinstance(valor, datetime):
        valor = (valor - datetime(1899, 12, 30)).days
    elif isinstance(valor, timedelta):
        valor = valor.days
    try:
        return Decimal(str(valor).strip().replace(',', '.')).quantize(Decimal('0.01'))
    except InvalidOperation:
        return None


def _anio(texto: str) -> int:
    n = int(texto)
    return n if n >= 1000 else 2000 + n % 100


def fecha(valor) -> tuple[Optional[date], str]:
    """(fecha, texto sobrante). Acepta datetime, 'd-m-aa[texto]', 'd/m/aaaa' y rangos 'd1-d2/m/aa' (toma el último día)."""
    if isinstance(valor, datetime):
        return valor.date(), ''
    if isinstance(valor, date):
        return valor, ''
    texto = str(valor or '').strip()
    rango = re.match(r'^(\d{1,2})\s*-\s*(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{2,4})\s*$', texto)
    simple = re.match(r'^(\d{1,2})\s*[-/.]+\s*(\d{1,2})\s*[-/.]+\s*(\d{2,4})(.*)$', texto)
    try:
        if rango:
            return date(_anio(rango[4]), int(rango[3]), int(rango[2])), ''
        if simple:
            return date(_anio(simple[3]), int(simple[2]), int(simple[1])), simple[4].strip()
    except ValueError:
        pass
    return None, ''


def hora(glosa) -> Optional[time]:
    """'misa 11:00', 'misa 07;00', 'misa 1600', 'misa :12:00' -> hora."""
    m = re.search(r'(?<!\d)(\d{1,2})\s*[:;.]?\s*(\d{2})(?!\d)', str(glosa or ''))
    if m and int(m[1]) < 24 and int(m[2]) < 60:
        return time(int(m[1]), int(m[2]))
    return None


def hora_por_defecto(codigo: str, importe: Decimal) -> time:
    """Sin hora en la glosa ni misa fija ese día."""
    if codigo in ('MISA_DIFUNTO', 'MISA_SALUD'):
        return time(7) if importe == 20 else time(17)
    return time(11)


def cantidad(importe: Decimal, precio: Decimal) -> int:
    """700 de bautismo a 350 = 2; si no es múltiplo exacto, 1."""
    if precio and precio > 0 and importe % precio == 0 and importe >= precio:
        return int(importe / precio)
    return 1


@dataclass
class Fila:
    hoja: str
    numero: int
    fecha: Optional[date]
    detalle: str          # normalizado
    detalle_original: str
    glosa: str
    recibo: str
    ingreso: Optional[Decimal]
    gasto: Optional[Decimal]
    errores: list = field(default_factory=list)

    @property
    def ref(self) -> str:
        return f'{self.hoja}!{self.numero}'

    @property
    def tipo_evento(self) -> Optional[str]:
        return EVENTOS.get(self.detalle) if self.ingreso else None


def leer_fila(hoja: str, numero: int, valores) -> Optional[Fila]:
    """None = fila vacía o encabezado repetido (se ignora sin reportar)."""
    a, b, c, d, e, f = (list(valores) + [None] * 6)[:6]
    detalle_txt = str(b or '').strip()
    if normalizar(detalle_txt) in ENCABEZADOS or str(e or '').strip().lower() == 'ingreso':
        return None
    f_fecha, sobrante = fecha(a)
    if not detalle_txt and sobrante:
        detalle_txt = sobrante  # '11-07-26MISA DE DIFUNTO'
    ingreso, gasto = monto(e), monto(f)
    if not detalle_txt and ingreso is None and gasto is None:
        return None
    fila = Fila(hoja, numero, f_fecha, normalizar(detalle_txt), detalle_txt, str(c or '').strip(),
                str(d if d is not None else '').strip(), ingreso, gasto)
    if f_fecha is None:
        fila.errores.append(f'Fecha no interpretable: {a!r}')
    if not detalle_txt:
        fila.errores.append('Sin detalle')
    if (ingreso is None) == (gasto is None):
        fila.errores.append('Debe tener un monto en INGRESO o en GASTOS (solo uno)')
    elif (ingreso or gasto) <= 0:
        fila.errores.append('Monto no válido')
    return fila
