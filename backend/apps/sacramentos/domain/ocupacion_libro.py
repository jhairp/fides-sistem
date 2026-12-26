"""
Capacidad de un libro sacramental y qué lugares le faltan (Python puro).

Un libro tiene `paginas` páginas con `partidas_por_pagina` lugares cada una. A una página le faltan tantas partidas
como lugares sin registro tenga. La numeración de las partidas no se usa para contar: en los libros históricos se
reinicia, salta y a veces es texto («REPOS»). Las anuladas ocupan su lugar, porque están escritas en el libro.
"""
import re
from collections import Counter

PAGINAS_BASE = 400
PARTIDAS_POR_PAGINA_BASE = 3
MAX_PAGINAS = 2000
MAX_PARTIDAS_POR_PAGINA = 100

MINIMO_PARA_SUGERIR = 10  # con menos registros no hay de dónde deducir la forma del libro


def pagina_de(folio):
    """Página a la que pertenece un folio: '89' y '89A' son la 89; None si no empieza con un número."""
    m = re.match(r'\d{1,6}(?!\d)', folio.strip())
    return int(m.group()) if m else None


def _paginas_sugeridas(por_pagina):
    """200 si los registros terminan alrededor de esa página (tolera un par de folios mal escritos), o None."""
    hasta_210 = [p for p in por_pagina if p <= 210]
    fuera = sum(n for p, n in por_pagina.items() if p > 210)
    if fuera > 2 or not hasta_210 or max(hasta_210) < 180:
        return None
    return max([200] + [p for p in hasta_210 if por_pagina[p] >= 2])


def _partidas_sugeridas(ubicaciones, por_pagina, actual):
    """Lugares por página según la numeración corrida (la partida 45 en la página 15 son 3), o None."""
    pares = [(pagina, int(partida)) for pagina, partida in ubicaciones if partida.isdigit() and int(partida)]
    if len(pares) >= MINIMO_PARA_SUGERIR:
        aciertos = {k: sum((partida + k - 1) // k == pagina for pagina, partida in pares) for k in range(1, 31)}
        k = max(aciertos, key=aciertos.get)
        if aciertos[k] >= 0.7 * len(pares):
            return k
    habitual = Counter(por_pagina.values()).most_common(1)[0][0]
    return habitual if len(por_pagina) >= MINIMO_PARA_SUGERIR and habitual > actual else None


def sugerir_capacidad(filas, paginas, partidas_por_pagina):
    """
    Capacidad que parece tener el libro según sus registros [(folio, partida)], si difiere de la guardada.
    Es solo una propuesta: quien tiene el libro en la mano decide. None = nada que proponer.
    """
    ubicaciones = [(pagina_de(f), p.strip()) for f, p in filas]
    ubicaciones = [(f, p) for f, p in ubicaciones if f]
    if len(ubicaciones) < MINIMO_PARA_SUGERIR:
        return None
    por_pagina = Counter(f for f, _ in ubicaciones)
    propuesta = {
        'paginas': (_paginas_sugeridas(por_pagina) if paginas == PAGINAS_BASE else None) or paginas,
        'partidas_por_pagina': (_partidas_sugeridas(ubicaciones, por_pagina, partidas_por_pagina)
                                if partidas_por_pagina == PARTIDAS_POR_PAGINA_BASE else None) or partidas_por_pagina,
    }
    return propuesta if propuesta != {'paginas': paginas, 'partidas_por_pagina': partidas_por_pagina} else None
