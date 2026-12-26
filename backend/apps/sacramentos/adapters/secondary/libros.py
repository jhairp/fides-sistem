"""Consultas de ocupación de los libros. Las reglas de qué cuenta como lugar vacío están en domain/ocupacion_libro.py."""
from collections import defaultdict

from django.db import connection

from apps.sacramentos.domain.ocupacion_libro import pagina_de, sugerir_capacidad
from .models import PartidaBaseModel


def lugares_ocupados(libro_ids):
    """{libro_id: lugares con partida}. En cada página cuentan como máximo los que caben. Misma lectura del folio que `pagina_de`."""
    if not libro_ids:
        return {}
    # Un número de 7 cifras o más ya pasa de MAX_PAGINAS: basta con cortar ahí para que quepa en un entero
    with connection.cursor() as cursor:
        cursor.execute(r"""
            SELECT l.id, COALESCE(SUM(LEAST(t.n, l.partidas_por_pagina)) FILTER (WHERE t.pagina BETWEEN 1 AND l.paginas), 0)
            FROM (
                SELECT libro_id, COUNT(*) AS n,
                       substring(btrim(numero_folio) from '^[0-9]{1,7}')::int AS pagina
                FROM partidas_base WHERE libro_id = ANY(%s::uuid[])
                GROUP BY 1, 3
            ) t JOIN libros_sacramentales l ON l.id = t.libro_id
            GROUP BY l.id
        """, [list(libro_ids)])
        return {libro: int(n) for libro, n in cursor.fetchall()}


def registros_por_pagina(libro):
    """
    ([{pagina, partidas: [{folio, partida}]}], fuera): solo las páginas con registros, en orden.
    `fuera` son los folios que no corresponden a ninguna página del libro (mal escritos o el libro es más largo).
    """
    paginas, fuera = defaultdict(list), []
    filas = PartidaBaseModel.objects.filter(libro=libro).order_by('numero_folio', 'numero_partida')
    for folio, partida in filas.values_list('numero_folio', 'numero_partida'):
        pagina = pagina_de(folio)
        cabe = pagina is not None and 1 <= pagina <= libro.paginas
        (paginas[pagina] if cabe else fuera).append({'folio': folio, 'partida': partida})
    return [{'pagina': p, 'partidas': paginas[p]} for p in sorted(paginas)], fuera


def sugerencias_de_capacidad(libros):
    """[{id, paginas, partidas_por_pagina}] de los libros que parecen tener otra capacidad."""
    libros = list(libros)
    filas = defaultdict(list)
    partidas = PartidaBaseModel.objects.filter(libro__in=[libro.pk for libro in libros])
    for libro_id, folio, partida in partidas.values_list('libro_id', 'numero_folio', 'numero_partida').iterator(5000):
        filas[libro_id].append((folio, partida))
    propuestas = ((libro, sugerir_capacidad(filas[libro.pk], libro.paginas, libro.partidas_por_pagina)) for libro in libros)
    return [{'id': str(libro.pk), **propuesta} for libro, propuesta in propuestas if propuesta]
