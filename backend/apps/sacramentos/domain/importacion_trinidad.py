"""
Reglas para importar el backup MySQL del sistema anterior de la Parroquia Santísima Trinidad.
Python puro: leer el .sql, limpiar textos, separar nombres y reconocer sacerdotes ya registrados.
"""
import re
import unicodedata
from difflib import SequenceMatcher

RELLENOS = {'', 'NINGUNA', 'NINGUNO', 'NNGUNA', 'NIGUNA', 'SIN DATOS', 'SIN DATO', 'NN', 'N N', 'DESCONOCIDO', 'DESCONOCIDA',
            'NO TIENE', 'SIN PADRE', 'S D', 'S N'}
PARTICULAS = {'DE', 'DEL', 'LA', 'LAS', 'LOS', 'VAN', 'VON', 'DER', 'DEN', 'DI', 'DA'}
TITULOS = {'P', 'PBRO', 'PADRE', 'RP', 'R', 'HNO', 'DIAC', 'MONS', 'ARZ', 'FR', 'FRAY', 'MG'}
ORDENES = r'\b(O\.? ?S\.? ?A|O\.? ?F\.? ?M|O\.? ?P|C\.? ?S\.? ?S\.? ?R|S\.? ?J|S\.? ?I|PASIONISTA)\b\.?'
# Variantes del mismo sacerdote que la comparación automática no une (mismos libros y años; revisado 2026-12-22)
ALIAS_SACERDOTES = {
    'PABLO AGRAMON': 'PABLO AGRAMONT SANGA',
    'PABLO AGRAMONT': 'PABLO AGRAMONT SANGA',
    'JAIME FERNANDEZ': 'JAIME FERNANDEZ RIVEROS',
    'MARCELO RAMIREZ': 'MARCELO RAMIREZ SIMON',
    'TEODODO GEUTJES': 'TEODORO GEUTGES',
    'TEODORO GUTJES': 'TEODORO GEUTGES',
    'MARCUS MEIJER': 'MARCUS MEYER',
    'M ARCUS MEYER': 'MARCUS MEYER',
    'JAIME POTSMAN': 'JAIME POSTMA',
    'LAMBERTO GELIEN': 'LAMBERTO GIELEN',
    'J AMESZ': 'JUAN AMESZ',
    'ARTHUR VIAMA F': 'ARTHUR VIANNA F',
    'HECTOR ESPINO': 'HECTOR ESPINO CORO',
    'JULIO CRUZ': 'JULIO CRUZ DURAN',
    'JORGE SALDIAS': 'JORGE SALDIAS PEDRAZA',
    'ENRIQUE EBBING': 'JUAN ENRIQUE EBBING',
}

_ESCAPES = {'n': '\n', 'r': '\r', 't': '\t', '0': ''}
_TEXTO = re.compile(r"[^'\\]*")
_LITERAL = re.compile(r'[^,)]*')


def leer_tablas(sql, tablas):
    """{tabla: [dict por fila]} con los INSERT de un volcado de phpMyAdmin. No ejecuta SQL."""
    datos = {t: [] for t in tablas}
    for m in re.finditer(r'^INSERT INTO `(\w+)` \(([^)]*)\) VALUES', sql, re.M):
        if m[1] in datos:
            columnas = re.findall(r'`(\w+)`', m[2])
            datos[m[1]] += [dict(zip(columnas, fila)) for fila in _filas(sql, m.end())]
    return datos


def _filas(s, i):
    while True:
        while s[i] in ' \r\n,':
            i += 1
        if s[i] == ';':
            return
        if s[i] != '(':
            raise ValueError(f'Volcado SQL no reconocido en la posición {i}')
        i += 1
        fila = []
        while s[i] != ')':
            if s[i] in ' ,':
                i += 1
            elif s[i] == "'":
                valor, i = _cadena(s, i + 1)
                fila.append(valor)
            else:
                m = _LITERAL.match(s, i)
                fila.append(None if m[0] == 'NULL' else m[0])
                i = m.end()
        i += 1
        yield fila


def _cadena(s, i):
    partes = []
    while True:
        m = _TEXTO.match(s, i)
        partes.append(m[0])
        i = m.end()
        if s[i] == '\\':
            partes.append(_ESCAPES.get(s[i + 1], s[i + 1]))
            i += 2
        elif s[i + 1] == "'":
            partes.append("'")
            i += 2
        else:
            return ''.join(partes), i + 1


def clave(texto):
    """Texto comparable: mayúsculas, sin tildes ni signos."""
    t = unicodedata.normalize('NFKD', str(texto or '').upper())
    return ' '.join(re.sub(r'[^A-Z0-9]+', ' ', ''.join(c for c in t if not unicodedata.combining(c))).split())


def limpiar(texto):
    """Mayúsculas sin guiones de relleno; None si no hay dato."""
    t = ' '.join(re.sub(r'-{2,}|\.{3,}', ' ', str(texto or '')).upper().split()).strip(' -.|*/,')
    return None if clave(t) in RELLENOS else t


def numero_libro(texto):
    """'18.0', ' 18 ' y '18|' son el libro '18'; '1 A' es '1A'."""
    t = re.sub(r'\.0$', '', str(texto or '').upper().replace('|', '').strip())
    return re.sub(r'\s+', '', t).lstrip('0') or None


def separar_apellidos(apellidos):
    """'DE LA CRUZ MAMANI' -> ('DE LA CRUZ', 'MAMANI')."""
    partes = (limpiar(apellidos) or '').split()
    if not partes:
        return None, None
    i = 0
    while i < len(partes) - 1 and partes[i] in PARTICULAS:
        i += 1
    return ' '.join(partes[:i + 1]), ' '.join(partes[i + 1:]) or None


def separar_nombre(completo, apellidos_hijo=()):
    """
    (nombres, paterno, materno) de un nombre en texto libre. El apellido que comparte con el hijo indica
    dónde empiezan los apellidos.
    """
    partes = (limpiar(completo) or '').split()
    if not partes:
        return None
    if len(partes) == 1:
        return partes[0], 'SIN APELLIDO', None
    compartidos = {clave(a) for a in apellidos_hijo if a}
    corte = next((i for i, p in enumerate(partes) if i and clave(p) in compartidos), None)
    if corte is None:
        corte = 2 if len(partes) >= 4 else len(partes) - 1
    while corte > 1 and partes[corte - 1] in PARTICULAS:
        corte -= 1
    paterno, materno = separar_apellidos(' '.join(partes[corte:]))
    return ' '.join(partes[:corte]), paterno or 'SIN APELLIDO', materno


def nombre_sacerdote(texto):
    """Nombre sin título ni orden religiosa. None si el texto no es un nombre (p. ej. una resolución)."""
    t = limpiar(texto)
    if not t or re.search(r'\d|RESOLU|DATOS|RECTIFIC', t):
        return None
    t = re.sub(ORDENES, ' ', t.replace('(', ' ').replace(')', ' '))
    partes = re.sub(r'[.,]+', ' ', t).split()
    while partes and partes[0] in TITULOS:
        partes = partes[1:]
    return ' '.join(partes) or None


def _misma_escritura(a, b):
    """Mismas palabras salvo errores de tipeo ('BUUNEN' / 'BUUMEN')."""
    pa, pb = a.split(), b.split()
    if len(pa) != len(pb) or len(pa) < 2:
        return False
    if any(min(len(x), len(y)) < 3 and x != y for x, y in zip(pa, pb)):
        return False
    return (all(SequenceMatcher(None, x, y).ratio() >= 0.72 for x, y in zip(pa, pb))
            and SequenceMatcher(None, a, b).ratio() >= 0.9)


def buscar_sacerdote(nombre, conocidos):
    """
    (clave encontrada, motivo) entre los `conocidos`. Motivos: 'IGUAL', 'TIPEO', 'POSIBLE' (un nombre contiene al
    otro o hay varios parecidos: no se une, se informa) o None.
    """
    k = clave(nombre)
    if k in conocidos:
        return k, 'IGUAL'
    palabras = set(k.split())
    iguales = [c for c in conocidos if set(c.split()) == palabras]
    if len(iguales) == 1:
        return iguales[0], 'IGUAL'
    tipeo = [c for c in conocidos if _misma_escritura(k, c)]
    if len(tipeo) == 1:
        return tipeo[0], 'TIPEO'
    contenidos = [c for c in conocidos if len(palabras & set(c.split())) >= 2
                  and (palabras <= set(c.split()) or set(c.split()) <= palabras)]
    posibles = tipeo or contenidos
    return (posibles[0], 'POSIBLE') if posibles else (None, None)
