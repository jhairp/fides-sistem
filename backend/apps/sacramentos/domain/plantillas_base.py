"""
Plantillas de certificado como lienzo (tipo Canva): una lista de elementos con posición en
milímetros sobre una hoja A4 (210 x 297 mm, origen arriba a la izquierda).

Elemento (diccionario JSON):
  id          identificador dentro de la plantilla
  tipo        'texto' (texto fijo) | 'campo' (dato de la partida) | 'linea'
  x, y        esquina superior izquierda, en mm
  ancho       ancho de la caja en mm (0 = sin caja: una sola línea desde x). En 'linea', su largo.
  texto       (texto) contenido fijo
  campo       (campo) clave del dato, ver CAMPOS_CERTIFICADO
  etiqueta    (campo) texto opcional antes del dato, p. ej. "Padre:"
  etiqueta_negrita  la etiqueta va en negrita (por defecto sí)
  tamano      tamaño de letra en puntos
  fuente      'Helvetica' | 'Times'
  negrita, cursiva
  alineacion  'izquierda' | 'centro' | 'derecha' (dentro de la caja)
  grosor      (linea) en puntos
  punteada    (linea)
  ajustar     (campo, con caja) reduce la letra para que el dato quepa en una sola línea
  imprimir    False = solo guía: se ve en el editor (p. ej. el texto que ya trae impreso el
              papel membretado) pero no sale en el PDF del certificado.

Módulo de datos puros: lo usan la migración de las plantillas base, las vistas y los tests.
"""

TIPOS_PLANTILLA = ('BAUTISMO', 'MATRIMONIO', 'COMUNION', 'CONFIRMACION')

_COMUNES_INICIO = [
    ('capilla', 'Capilla / parroquia'),
    ('presbitero', 'Presbítero suscrito'),
    ('libro', 'Nº de libro'),
    ('folio', 'Página (folio)'),
    ('partida', 'Nº de partida'),
    ('fecha_sacramento', 'Fecha del sacramento'),
    ('fecha_sacramento_dia', 'Fecha del sacramento: día'),
    ('fecha_sacramento_mes', 'Fecha del sacramento: mes'),
    ('fecha_sacramento_anio', 'Fecha del sacramento: año'),
]
_COMUNES_FIN = [
    ('padrino', 'Padrino'),
    ('madrina', 'Madrina'),
    ('padrinos', 'Padrinos (padrino y madrina)'),
    ('celebrante', 'Sacerdote celebrante'),
    ('certificador', 'Sacerdote que certifica'),
    ('notas', 'Notas marginales'),
    ('ciudad', 'Ciudad'),
    ('fecha_emision', 'Fecha de emisión'),
    ('fecha_emision_dia', 'Fecha de emisión: día'),
    ('fecha_emision_mes', 'Fecha de emisión: mes'),
    ('fecha_emision_anio', 'Fecha de emisión: año'),
    ('lugar_fecha_emision', 'Ciudad y fecha de emisión'),
]
_REG_CIVIL = [
    ('reg_civil_oficialia', 'Registro civil: oficialía'),
    ('reg_civil_libro', 'Registro civil: libro'),
    ('reg_civil_partida', 'Registro civil: partida'),
]
_TITULAR_SIMPLE = [
    ('titular', 'Nombre completo (nombres y apellidos)'),
    ('titular_apellidos', 'Apellidos y nombres'),
    ('sufijo_genero', 'Terminación hijo/hija (o / a)'),
    ('padre', 'Padre'),
    ('madre', 'Madre'),
]

CAMPOS_CERTIFICADO = {
    'BAUTISMO': _COMUNES_INICIO + _TITULAR_SIMPLE + [
        ('fecha_nacimiento', 'Fecha de nacimiento'),
        ('lugar_nacimiento', 'Lugar de nacimiento'),
    ] + _REG_CIVIL + _COMUNES_FIN,
    'MATRIMONIO': _COMUNES_INICIO + [
        ('novio', 'Esposo (apellidos y nombres)'),
        ('bautismo_novio', 'Esposo: parroquia de bautismo'),
        ('padre_novio', 'Esposo: padre'),
        ('madre_novio', 'Esposo: madre'),
        ('novia', 'Esposa (apellidos y nombres)'),
        ('bautismo_novia', 'Esposa: parroquia de bautismo'),
        ('padre_novia', 'Esposa: padre'),
        ('madre_novia', 'Esposa: madre'),
        ('testigos', 'Testigos'),
        ('civil_lugar_fecha', 'Matrimonio civil: lugar y fecha'),
    ] + _REG_CIVIL + _COMUNES_FIN,
    'COMUNION': _COMUNES_INICIO + _TITULAR_SIMPLE + [
        ('bautismo', 'Parroquia de bautismo'),
    ] + _COMUNES_FIN,
    'CONFIRMACION': _COMUNES_INICIO + _TITULAR_SIMPLE + [
        ('bautismo', 'Parroquia de bautismo'),
    ] + _COMUNES_FIN,
}

ALINEACIONES = ('izquierda', 'centro', 'derecha')
FUENTES = ('Helvetica', 'Times')


# ---------------------------------------------------------------- constructores de elementos

def texto(x, y, contenido, tamano=11, negrita=False, cursiva=False, fuente='Helvetica',
          alineacion='izquierda', ancho=0, imprimir=True):
    return {'tipo': 'texto', 'x': x, 'y': y, 'ancho': ancho, 'texto': contenido, 'tamano': tamano,
            'fuente': fuente, 'negrita': negrita, 'cursiva': cursiva, 'alineacion': alineacion,
            'imprimir': imprimir}


def campo(x, y, clave, etiqueta='', tamano=11, negrita=False, cursiva=False, fuente='Helvetica',
          alineacion='izquierda', ancho=0, etiqueta_negrita=True, ajustar=False, imprimir=True):
    return {'tipo': 'campo', 'x': x, 'y': y, 'ancho': ancho, 'campo': clave, 'etiqueta': etiqueta,
            'etiqueta_negrita': etiqueta_negrita, 'ajustar': ajustar, 'tamano': tamano, 'fuente': fuente, 'negrita': negrita,
            'cursiva': cursiva, 'alineacion': alineacion, 'imprimir': imprimir}


def linea(x, y, largo, grosor=0.5, punteada=False, imprimir=True):
    return {'tipo': 'linea', 'x': x, 'y': y, 'ancho': largo, 'grosor': grosor, 'punteada': punteada,
            'imprimir': imprimir}


def _numerar(elementos):
    for i, e in enumerate(elementos, start=1):
        e['id'] = f'e{i}'
    return elementos


# ---------------------------------------------------------------- formatos base

ARQUIDIOCESIS = 'ARQUIDIÓCESIS DE NUESTRA SEÑORA DE LA PAZ - BOLIVIA'
PIE_OFICIAL = ('Conforme a Ley toda raspadura o corrección invalida el presente Certificado • Propiedad exclusiva '
               'de la Arquidiócesis de Nuestra Señora de La Paz. Su reproducción está prohibida y penada por la Ley '
               '(Código Penal Art. 362).')
TEXTO_LEGAL_BAUTISMO = (
    "Los datos que anteceden son copia fiel y auténtica del original de referencia. El presente "
    "Certificado Oficial De La Iglesia Católica sólo certifica que la persona citada es su feligrés "
    "(c.877). Los datos del lugar, fecha de nacimiento y filiación, conforme a la Ley Boliviana "
    "desde el año 1940 corresponde a la citada Oficial del Registro Civil (Código Civil Art. 1526)"
)


def base_bautismo():
    """El formato que ya imprimía el sistema (cuerpo completo sobre la hoja membretada)."""
    x = 25
    e = [
        texto(15, 14, ARQUIDIOCESIS, 15, negrita=True, fuente='Times', alineacion='centro', ancho=180, imprimir=False),
        texto(25, 31, 'CERTIFICADO OFICIAL DE BAUTISMO', 18, negrita=True, alineacion='centro', ancho=160),
        campo(x, 46, 'capilla', 'IGLESIA PARROQUIAL DE:'),
        campo(x, 54, 'presbitero', 'El Suscrito Presbítero:'),
        texto(x, 62, 'CERTIFICA:', negrita=True),
        campo(x, 70, 'libro', 'Que en el libro:'),
        campo(70, 70, 'folio', 'De Bautismo De Este Archivo Parroquial, Página:'),
        campo(x, 78, 'partida', 'Número:'),
        texto(70, 78, 'se halla inscrita la partida bautismal de:', negrita=True),
        campo(40, 88, 'titular', tamano=14, negrita=True, alineacion='centro', ancho=145, ajustar=True),
        linea(40, 94.5, 145),
        texto(40, 95.5, 'Apellidos y Nombres', 8, alineacion='centro', ancho=145),
        campo(x, 104, 'fecha_sacramento', 'Fecha de bautismo:'),
        campo(x, 112, 'lugar_nacimiento', 'Lugar de nacimiento:'),
        campo(x, 120, 'fecha_nacimiento', 'Fecha de nacimiento:'),
        campo(x, 128, 'padre', 'Padre:'),
        campo(x, 136, 'madre', 'Madre:'),
        campo(x, 144, 'padrino', 'Padrino:'),
        campo(x, 152, 'madrina', 'Madrina:'),
        campo(x, 160, 'reg_civil_oficialia', 'Oficialía de registro civil:'),
        campo(110, 160, 'reg_civil_libro', 'libro:'),
        campo(150, 160, 'reg_civil_partida', 'partida:'),
        campo(x, 168, 'certificador', 'Certifica:'),
        campo(x, 176, 'notas', 'Notas marginales:', tamano=10, ancho=160),
        texto(30, 192, TEXTO_LEGAL_BAUTISMO, 9, ancho=150),
        campo(x, 214, 'lugar_fecha_emision', tamano=12, negrita=True),
    ]
    return _numerar(e)


def base_matrimonio():
    """Modelo oficial del certificado de matrimonio cristiano católico (Arquidiócesis de La Paz)."""
    x, t = 19.7, 12
    e = [
        texto(15, 11.4, ARQUIDIOCESIS, 16, negrita=True, fuente='Times', alineacion='centro', ancho=180,
              imprimir=False),
        texto(148, 19.6, 'Nº ________', 14, imprimir=False),
        texto(15, 29.5, 'CERTIFICADO OFICIAL DE MATRIMONIO CRISTIANO CATÓLICO', 15, negrita=True,
              alineacion='centro', ancho=180),
        texto(x, 44.8, 'IGLESIA PARROQUIAL DE:', t, negrita=True),
        campo(80.6, 44.8, 'capilla', tamano=t, negrita=True),
        texto(x, 53.2, 'El suscrito presbítero:', t, negrita=True),
        campo(93.8, 53.2, 'presbitero', tamano=t, negrita=True),
        texto(x, 61.5, 'De esta Parroquia, CERTIFICA:', t, negrita=True),
        campo(x, 70, 'libro', 'Que en el Libro de Matrimonios Nº', tamano=t, negrita=True),
        campo(104, 70, 'folio', 'Página:', tamano=t, negrita=True),
        campo(145, 70, 'partida', 'Número:', tamano=t, negrita=True),
        texto(x, 78.5, 'Se halla inscrita la siguiente Partida Matrimonial:', t, negrita=True),
        campo(x, 86.8, 'fecha_sacramento', 'Fecha de matrimonio:', tamano=t, negrita=True),
        campo(36, 95.4, 'novio', tamano=16, negrita=True, alineacion='centro', ancho=150, ajustar=True),
        linea(36, 102.5, 150),
        texto(36, 104.5, 'Apellidos y nombres del esposo', 9, alineacion='centro', ancho=150),
        campo(x, 113.8, 'bautismo_novio', 'Bautizado en la parroquia de:', tamano=t, negrita=True),
        campo(x, 122.2, 'padre_novio', 'Padre:', tamano=t, negrita=True),
        campo(x, 130.6, 'madre_novio', 'Madre:', tamano=t, negrita=True),
        campo(38, 138.7, 'novia', tamano=16, negrita=True, alineacion='centro', ancho=148, ajustar=True),
        linea(38, 145.8, 148),
        texto(38, 147.8, 'Apellidos y nombres de la esposa', 9, alineacion='centro', ancho=148),
        campo(x, 157.6, 'bautismo_novia', 'Bautizada en la parroquia de:', tamano=t, negrita=True),
        campo(x, 165.8, 'padre_novia', 'Padre:', tamano=t, negrita=True),
        campo(x, 174.2, 'madre_novia', 'Madre:', tamano=t, negrita=True),
        campo(x, 182.6, 'padrino', 'Padrino:', tamano=t, negrita=True),
        campo(x, 191.1, 'madrina', 'Madrina:', tamano=t, negrita=True),
        campo(x, 199.6, 'civil_lugar_fecha', 'Lugar y fecha de matrimonio civil:', tamano=t, negrita=True),
        campo(x, 208, 'reg_civil_oficialia', 'Oficialía del registro civil:', tamano=t, negrita=True),
        campo(84, 208, 'reg_civil_libro', 'libro:', tamano=t, negrita=True),
        campo(118, 208, 'reg_civil_partida', 'partida:', tamano=t, negrita=True),
        campo(x, 216.5, 'certificador', 'Certificado por:', tamano=t, negrita=True),
        campo(x, 224.8, 'notas', 'Notas marginales:', tamano=t, negrita=True, ancho=172),
        campo(x, 233.3, 'lugar_fecha_emision', tamano=t, negrita=True),
        texto(10, 242, PIE_OFICIAL, 8, cursiva=True, ancho=190, imprimir=False),
    ]
    return _numerar(e)


def base_simple(tipo):
    """
    Hoja preimpresa de confirmación (también se usa para primera comunión): el papel ya trae
    los textos y las líneas (guías, no se imprimen); el sistema imprime solo los datos.
    """
    g = dict(fuente='Times', cursiva=True, tamano=13, imprimir=False)
    d = dict(tamano=10.5)
    pg = dict(punteada=True, imprimir=False, grosor=0.4)
    e = [
        texto(13, 20.7, 'CERTIFICADO DE CONFIRMACIÓN', 18, negrita=True, fuente='Times', imprimir=False),
        texto(148, 21.5, 'Nº ________', 14, imprimir=False),
        texto(15, 33, ARQUIDIOCESIS, 15, negrita=True, fuente='Times', alineacion='centro', ancho=180,
              imprimir=False),
        linea(12.7, 48.6, 179, **pg),
        texto(13, 51.4, 'CERTIFICA: Que en el Libro', **g),
        linea(63, 56.5, 35, **pg),
        texto(99, 51.4, 'de Confirmaciones, perteneciente a', **g),
        linea(159, 56.5, 33, **pg),
        linea(13, 62.5, 86, **pg),
        texto(100, 57.4, ', página', **g),
        linea(113, 62.5, 23, **pg),
        texto(137.5, 57.4, 'Nº', **g),
        linea(143, 62.5, 21, **pg),
        texto(166, 57.4, 'de este archivo', **g),
        texto(13, 66.4, 'arzobispal se encuentra la siguiente partida:', **g),
        linea(13, 80, 179, **pg),
        texto(13, 80.4, 'hij', **g),
        texto(23, 80.4, 'de', **g),
        linea(29, 85.5, 81, **pg),
        texto(111, 80.4, 'y de', **g),
        linea(120, 85.5, 72, **pg),
        texto(13, 88.4, 'fue confirmado por', **g),
        linea(44, 93.5, 66, **pg),
        texto(111, 88.4, 'el', **g),
        linea(116, 93.5, 10, **pg),
        texto(127, 88.4, 'de', **g),
        linea(132, 93.5, 41, **pg),
        texto(173.5, 88.4, 'de', **g),
        linea(178, 93.5, 14, **pg),
        texto(13, 96.4, 'habiendo sido', **g),
        linea(36, 101.5, 12, **pg),
        texto(49, 96.4, 'adrin', **g),
        linea(58, 101.5, 8, **pg),
        linea(68, 101.5, 124, **pg),
        linea(13, 109.5, 73, **pg),
        texto(87, 104.4, 'Certifico', **g),
        linea(102, 109.5, 90, **pg),
        texto(89, 121.4, 'La Paz,', **g),
        linea(102, 126.5, 12, **pg),
        texto(115.5, 121.4, 'de', **g),
        linea(121, 126.5, 48, **pg),
        texto(170, 121.4, 'de 20', **g),
        linea(181, 126.5, 10, **pg),
        texto(11, 156, 'Propiedad exclusiva de la Arquidiócesis de Nuestra Señora de La Paz. Su reproducción está '
                       'prohibida y penada por la Ley (Código Penal Art. 362).', 8, cursiva=True, ancho=190,
              imprimir=False),
        # Datos que imprime el sistema
        campo(13, 42.3, 'presbitero', alineacion='centro', ancho=179, ajustar=True, **d),
        campo(63, 50.8, 'libro', alineacion='centro', ancho=35, **d),
        campo(18, 57.3, 'capilla', ancho=81, ajustar=True, **d),
        campo(113, 57.3, 'folio', alineacion='centro', ancho=23, **d),
        campo(143, 57.3, 'partida', alineacion='centro', ancho=21, **d),
        campo(13, 74.3, 'titular', alineacion='centro', ancho=179, ajustar=True, **d),
        campo(18.5, 81.3, 'sufijo_genero', **d),
        campo(29, 81.3, 'padre', alineacion='centro', ancho=81, ajustar=True, **d),
        campo(120, 81.3, 'madre', alineacion='centro', ancho=72, ajustar=True, **d),
        campo(45, 89.3, 'celebrante', ancho=65, ajustar=True, **d),
        campo(116, 89.3, 'fecha_sacramento_dia', alineacion='centro', ancho=10, **d),
        campo(132, 89.3, 'fecha_sacramento_mes', alineacion='centro', ancho=41, **d),
        campo(178, 89.3, 'fecha_sacramento_anio', alineacion='centro', ancho=14, **d),
        campo(69, 97.3, 'padrinos', ancho=123, ajustar=True, **d),
        campo(103, 105.3, 'certificador', ancho=89, ajustar=True, **d),
        campo(102, 121.3, 'fecha_emision_dia', alineacion='centro', ancho=12, **d),
        campo(121, 121.3, 'fecha_emision_mes', alineacion='centro', ancho=48, **d),
        campo(176, 118.8, 'fecha_emision_anio', **d),
    ]
    if tipo == 'COMUNION':
        # Como se corrige a mano la hoja de confirmación para primera comunión
        e += [
            texto(66, 13.5, 'PRIMERA COMUNIÓN', 14, negrita=True),
            texto(104, 47, 'Primera Comunión', 11, cursiva=True, fuente='Times'),
        ]
    return _numerar(e)


def elementos_base(tipo):
    if tipo == 'BAUTISMO':
        return base_bautismo()
    if tipo == 'MATRIMONIO':
        return base_matrimonio()
    return base_simple(tipo)


NOMBRES_BASE = {
    'BAUTISMO': 'BASE BAUTISMO',
    'MATRIMONIO': 'BASE MATRIMONIO',
    'COMUNION': 'BASE PRIMERA COMUNIÓN',
    'CONFIRMACION': 'BASE CONFIRMACIÓN',
}
