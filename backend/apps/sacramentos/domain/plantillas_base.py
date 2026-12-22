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
  alto        (campo, con caja) alto máximo en mm: reduce la letra (hasta 6 pt) para que todas
              las líneas quepan; 0 o ausente = sin límite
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
          alineacion='izquierda', ancho=0, etiqueta_negrita=True, ajustar=False, imprimir=True, alto=0):
    e = {'tipo': 'campo', 'x': x, 'y': y, 'ancho': ancho, 'campo': clave, 'etiqueta': etiqueta,
         'etiqueta_negrita': etiqueta_negrita, 'ajustar': ajustar, 'tamano': tamano, 'fuente': fuente, 'negrita': negrita,
         'cursiva': cursiva, 'alineacion': alineacion, 'imprimir': imprimir}
    if alto:
        e['alto'] = alto
    return e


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


PT = 0.3528  # mm por punto: y = línea base del modelo - tamaño


def _y(base, tam=11):
    """Arriba de la caja a partir de la línea base medida en el modelo de Word (mm)."""
    return round(base - tam * PT, 1)


def base_bautismo():
    """Modelo de Word "CERTIFICADO OFICIAL DE BAUTISMO" del Santuario (Arial; cuerpo sobre la hoja membretada)."""
    x = 30
    n = dict(negrita=True)
    e = [
        texto(15, 14, ARQUIDIOCESIS, 15, negrita=True, fuente='Times', alineacion='centro', ancho=180, imprimir=False),
        texto(x, _y(59.0, 22), 'CERTIFICADO OFICIAL DE BAUTISMO', 22, negrita=True, alineacion='centro', ancho=150),
        texto(x, _y(73.3), 'IGLESIA PARROQUIAL DE:', negrita=True),
        campo(92.5, _y(73.3), 'capilla', **n),
        campo(x, _y(81.9), 'presbitero', 'El Suscrito Presbítero:'),
        texto(x, _y(90.5), 'CERTIFICA:', negrita=True),
        campo(x, _y(99.2), 'libro', 'Que en el libro:', **n),
        campo(69, _y(99.2), 'folio', 'De Bautismo De Este Archivo Parroquial, Página:'),
        campo(x, _y(107.8), 'partida', 'Número:', **n),
        texto(62.1, _y(107.8), 'se halla inscrita la partida bautismal de:', negrita=True),
        campo(43.3, _y(116.8, 12), 'titular', tamano=12, negrita=True, alineacion='centro', ancho=151.8, ajustar=True),
        linea(43.3, 119, 151.8),
        texto(x, _y(124.6, 8), 'Apellidos y Nombres', 8, alineacion='centro', ancho=150),
        campo(x, _y(132.8), 'fecha_sacramento', 'Fecha de bautismo:', **n),
        campo(x, _y(141.5), 'lugar_nacimiento', 'Lugar de nacimiento:', **n),
        campo(x, _y(150.1), 'fecha_nacimiento', 'Fecha de nacimiento:', **n),
        campo(x, _y(158.8), 'padre', 'Padre:', **n),
        campo(x, _y(167.4), 'madre', 'Madre:', **n),
        campo(x, _y(176.1), 'padrino', 'Padrino:', **n),
        campo(x, _y(184.7), 'madrina', 'Madrina:', **n),
        campo(x, _y(193.3), 'reg_civil_oficialia', 'Oficialía de registro civil:', **n),
        campo(92.5, _y(193.3), 'reg_civil_libro', 'libro:', **n),
        campo(135.5, _y(193.3), 'reg_civil_partida', 'Partida:', **n),
        campo(x, _y(202.0), 'certificador', 'Certifica:', **n),
        campo(x, _y(210.6), 'notas', 'Notas marginales:', ancho=150, alto=8.2, **n),
        texto(31.9, _y(218.6, 9), TEXTO_LEGAL_BAUTISMO, 9, ancho=129),
        campo(x, _y(240.3, 14), 'lugar_fecha_emision', tamano=14, negrita=True),
    ]
    return _numerar(e)


def base_matrimonio():
    """Modelo de Word "CERTIFICADO OFICIAL DE MATRIMONIO CRISTIANO CATÓLICO" del Santuario (Times New Roman)."""
    x = 20
    n = dict(negrita=True, fuente='Times')
    e = [
        texto(15, 11.4, ARQUIDIOCESIS, 16, negrita=True, fuente='Times', alineacion='centro', ancho=180,
              imprimir=False),
        texto(148, 19.6, 'Nº ________', 14, imprimir=False),
        texto(x, _y(46.7, 14), 'CERTIFICADO OFICIAL DE MATRIMONIO CRISTIANO CATÓLICO', 14, alineacion='centro',
              ancho=178.4, **n),
        texto(x, _y(60.0), 'IGLESIA PARROQUIAL DE:', **n),
        campo(82.5, _y(60.0), 'capilla', **n),
        texto(x, _y(68.6), 'El suscrito presbítero:', **n),
        campo(82.5, _y(68.6), 'presbitero', **n),
        texto(x, _y(77.3), 'De esta parroquia, CERTIFICA:', **n),
        campo(x, _y(85.9), 'libro', 'Que en el libro de matrimonios Nº:', **n),
        campo(101.8, _y(85.9), 'folio', 'página:', **n),
        campo(146, _y(85.9), 'partida', 'número:', **n),
        texto(x, _y(94.6), 'Se halla inscrita la siguiente partida matrimonial:', **n),
        campo(106.2, _y(94.6), 'fecha_sacramento', 'Fecha de matrimonio:', **n),
        campo(24.4, _y(104.2, 14), 'novio', tamano=14, alineacion='centro', ancho=169.6, ajustar=True, **n),
        linea(37.4, 107.2, 153.5),
        texto(x, _y(112.6, 9), 'Apellidos y nombres del esposo', 9, fuente='Times', alineacion='centro', ancho=178.4),
        campo(x, _y(121.0), 'bautismo_novio', 'Bautizado en la parroquia de:', **n),
        campo(x, _y(129.6), 'padre_novio', 'Padre:', **n),
        campo(x, _y(138.3), 'madre_novio', 'Madre:', **n),
        campo(24.4, _y(147.9, 14), 'novia', tamano=14, alineacion='centro', ancho=169.6, ajustar=True, **n),
        linea(38.4, 150.5, 153.6),
        texto(x, _y(156.3, 9), 'Apellidos y nombres de la esposa', 9, fuente='Times', alineacion='centro', ancho=178.4),
        campo(x, _y(164.7), 'bautismo_novia', 'Bautizada en la parroquia de:', **n),
        campo(x, _y(173.3), 'padre_novia', 'Padre:', **n),
        campo(x, _y(182.0), 'madre_novia', 'Madre:', **n),
        campo(x, _y(190.6), 'padrino', 'Padrino:', **n),
        campo(x, _y(199.3), 'madrina', 'Madrina:', **n),
        campo(x, _y(207.9), 'civil_lugar_fecha', 'Lugar y fecha de matrimonio civil:', **n),
        campo(x, _y(216.6), 'reg_civil_oficialia', 'Oficialía del registro civil:', **n),
        campo(95, _y(216.6), 'reg_civil_libro', 'libro:', **n),
        campo(132.4, _y(216.6), 'reg_civil_partida', 'partida:', **n),
        campo(x, _y(225.2), 'certificador', 'Certificado por:', **n),
        campo(x, _y(233.8), 'notas', 'Notas marginales:', ancho=178, alto=8.5, **n),
        campo(x, _y(242.8, 12), 'lugar_fecha_emision', tamano=12, **n),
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
