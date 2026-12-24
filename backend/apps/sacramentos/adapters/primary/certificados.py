"""
Datos que se imprimen en los certificados: valores de cada campo de plantilla
(domain/plantillas_base.CAMPOS_CERTIFICADO) a partir de la partida, y la partida de ejemplo
para las vistas previas de las plantillas.
"""
import re
from datetime import date
from types import SimpleNamespace as N

from apps.sacramentos.adapters.secondary.certificado_pdf import MESES, fecha_larga
from apps.sacramentos.domain.plantillas_base import CAMPOS_CERTIFICADO
from apps.sacramentos.models import CapillaModel, NotaMarginalModel, PersonaModel, PlantillaCertificadoModel

CAMPO_CAPILLA = {
    'BAUTISMO': 'plantilla_bautismo',
    'MATRIMONIO': 'plantilla_matrimonio',
    'COMUNION': 'plantilla_comunion',
    'CONFIRMACION': 'plantilla_confirmacion',
}
SIN_REGISTRO = '-----'
TITULO_SACERDOTE = re.compile(r'(P\.|P |PADRE |PBRO|MONS)', re.IGNORECASE)


def _nombre(persona):
    return str(persona) if persona else ''


def _con_titulo(sacerdote):
    """Antepone "P." al nombre del sacerdote, salvo que ya traiga su título."""
    sacerdote = (sacerdote or '').strip()
    return sacerdote if not sacerdote or TITULO_SACERDOTE.match(sacerdote) else f'P. {sacerdote}'


def _sacerdotes_con_titulo(v):
    return {k: _con_titulo(v[k]) for k in ('presbitero', 'certificador')}


def _apellidos_nombres(persona):
    """Como en el certificado oficial: apellidos y luego nombres."""
    if not persona:
        return ''
    return ' '.join(filter(None, [persona.apellido_paterno, persona.apellido_materno, persona.nombres])).strip()


def _nombre_capilla(capilla):
    return capilla.nombre if capilla else ''


def _partes_fecha(prefijo, valor):
    if not valor:
        return {f'{prefijo}': '', f'{prefijo}_dia': '', f'{prefijo}_mes': '', f'{prefijo}_anio': ''}
    return {
        prefijo: fecha_larga(valor),
        f'{prefijo}_dia': f'{valor.day:02d}',
        f'{prefijo}_mes': MESES[valor.month - 1].upper(),
        f'{prefijo}_anio': str(valor.year),
    }


def plantilla_de_capilla(capilla, tipo):
    """Plantilla que usa la capilla para el sacramento (si está activa) o la base del sacramento."""
    plantilla = getattr(capilla, CAMPO_CAPILLA[tipo], None) if isinstance(capilla, CapillaModel) else None
    if plantilla and plantilla.estado == 'ACTIVA':
        return plantilla
    return PlantillaCertificadoModel.objects.filter(es_base=True, tipo_sacramento=tipo).first()


def valores_comunes(p, presbitero, notas, padrino=None, madrina=None, hoy=None):
    capilla = p.libro.capilla
    ciudad = (getattr(capilla, 'ciudad', '') or 'LA PAZ').title()
    hoy = hoy or date.today()
    v = {
        'capilla': capilla.nombre,
        'presbitero': presbitero,
        'libro': p.libro.numero_libro,
        'folio': p.numero_folio,
        'partida': p.numero_partida,
        'padrino': _nombre(padrino),
        'madrina': _nombre(madrina),
        'padrinos': ' Y '.join(filter(None, [_nombre(padrino), _nombre(madrina)])),
        'celebrante': _nombre(p.sacerdote_celebrante),
        'certificador': _nombre(p.sacerdote_certificador),
        'notas': notas or 'NINGUNA',
        'ciudad': ciudad,
        'lugar_fecha_emision': f'{ciudad}, {fecha_larga(hoy)}',
    }
    v.update(_partes_fecha('fecha_sacramento', p.fecha_sacramento))
    v.update(_partes_fecha('fecha_emision', hoy))
    return v


def _registro_civil(fuente, vacio):
    return {
        'reg_civil_oficialia': fuente.reg_civil_oficialia or vacio,
        'reg_civil_libro': fuente.reg_civil_libro or vacio,
        'reg_civil_partida': fuente.reg_civil_partida or vacio,
    }


def _titular_simple(titular, padre, madre):
    return {
        'titular': _nombre(titular),
        'titular_apellidos': _apellidos_nombres(titular),
        'sufijo_genero': 'a' if getattr(titular, 'sexo', '') == 'F' else 'o',
        'padre': _nombre(padre),
        'madre': _nombre(madre),
    }


def valores_bautismo(b, presbitero, notas, hoy=None):
    bt = b.bautizado
    comunes = valores_comunes(b.partida, presbitero, notas, b.padrino, b.madrina, hoy)
    return {
        **comunes,
        **_sacerdotes_con_titulo(comunes),
        **_titular_simple(bt, b.padre, b.madre),
        'fecha_nacimiento': fecha_larga(bt.fecha_nacimiento),
        'lugar_nacimiento': bt.lugar_nacimiento or '',
        **_registro_civil(bt, SIN_REGISTRO),
    }


def valores_matrimonio(m, presbitero, notas, hoy=None):
    lugar = m.reg_civil_lugar or ''
    # Lo importado de Access ya trae la fecha en el mismo texto ("LA PAZ 12/05/1980")
    fecha = '' if re.search(r'\d{4}', lugar) else fecha_larga(m.reg_civil_fecha)
    civil = ' '.join(filter(None, [lugar, fecha]))
    comunes = valores_comunes(m.partida, presbitero, notas, m.padrino, m.madrina, hoy)
    return {
        **comunes,
        **_sacerdotes_con_titulo(comunes),
        'novio': _apellidos_nombres(m.novio),
        'bautismo_novio': _nombre_capilla(m.capilla_bautismo_novio),
        'padre_novio': _nombre(m.padre_novio),
        'madre_novio': _nombre(m.madre_novio),
        'novia': _apellidos_nombres(m.novia),
        'bautismo_novia': _nombre_capilla(m.capilla_bautismo_novia),
        'padre_novia': _nombre(m.padre_novia),
        'madre_novia': _nombre(m.madre_novia),
        'testigos': ' / '.join(filter(None, [_nombre(m.testigo_1), _nombre(m.testigo_2)])),
        'civil_lugar_fecha': civil or 'SIN DATOS',
        **_registro_civil(m, SIN_REGISTRO),
    }


def valores_simple(d, titular, presbitero, notas, hoy=None):
    return {
        **valores_comunes(d.partida, presbitero, notas, d.padrino, d.madrina, hoy),
        **_titular_simple(titular, d.padre, d.madre),
        'bautismo': _nombre_capilla(d.capilla_bautismo),
    }


def valores_partida(tipo, detalle, presbitero, notas, hoy=None):
    if tipo == 'BAUTISMO':
        return valores_bautismo(detalle, presbitero, notas, hoy)
    if tipo == 'MATRIMONIO':
        return valores_matrimonio(detalle, presbitero, notas, hoy)
    titular = detalle.comulgante if tipo == 'COMUNION' else detalle.confirmado
    return valores_simple(detalle, titular, presbitero, notas, hoy)


def notas_de_partida(p):
    notas = [p.observaciones] if p.observaciones else []
    notas += [f"{x.tipo_anotacion}: {x.descripcion}"
              for x in NotaMarginalModel.objects.filter(partida_bautismo__partida=p)]
    return ' / '.join(notas)


# ---------------------------------------------------------------- partida de ejemplo

def _persona(nombres, paterno, materno='', sexo='M'):
    return PersonaModel(nombres=nombres, apellido_paterno=paterno, apellido_materno=materno, sexo=sexo,
                        fecha_nacimiento=date(2008, 5, 12), lugar_nacimiento='LA PAZ',
                        reg_civil_oficialia='2148', reg_civil_libro='2-77', reg_civil_partida='168')


def valores_ejemplo(tipo, presbitero=''):
    """Valores ficticios (nombres inventados, en memoria, nunca se guardan) para ver una plantilla."""
    capilla = N(nombre='PARROQUIA SANTÍSIMA TRINIDAD', ciudad='LA PAZ')
    p = N(libro=N(numero_libro='10', capilla=capilla), numero_folio='133', numero_partida='396',
          fecha_sacramento=date(2023, 3, 16), sacerdote_certificador=_persona('P. JOSÉ', 'GARCÍA', 'LÓPEZ'),
          sacerdote_celebrante=_persona('P. JOSÉ', 'GARCÍA', 'LÓPEZ'), observaciones='')
    presbitero = presbitero or 'P. ANTONIO RAMOS VARGAS'
    padres = dict(padre=_persona('PEDRO', 'PÉREZ', 'MAMANI'), madre=_persona('MARÍA', 'QUISPE', 'CONDORI', 'F'),
                  padrino=_persona('LUIS', 'TORREZ'), madrina=_persona('ROSA', 'DE TORREZ', sexo='F'))
    hoy = date(2024, 3, 25)
    if tipo == 'MATRIMONIO':
        m = N(partida=p, novio=_persona('CARLOS', 'MENDOZA', 'ROJAS'), novia=_persona('LUCÍA', 'FLORES', 'ARCE', 'F'),
              padre_novio=_persona('JORGE', 'MENDOZA'), madre_novio=_persona('ELENA', 'ROJAS', sexo='F'),
              padre_novia=_persona('RAÚL', 'FLORES'), madre_novia=_persona('CARMEN', 'ARCE', sexo='F'),
              padrino=padres['padrino'], madrina=padres['madrina'], testigo_1=None, testigo_2=None,
              capilla_bautismo_novio=N(nombre='ACHIRI'), capilla_bautismo_novia=N(nombre='ITALAQUE'),
              reg_civil_lugar='', reg_civil_fecha=None, reg_civil_oficialia='', reg_civil_libro='',
              reg_civil_partida='')
        return valores_matrimonio(m, presbitero, '', hoy)
    titular = _persona('JUAN CARLOS', 'PÉREZ', 'QUISPE')
    if tipo == 'BAUTISMO':
        return valores_bautismo(N(partida=p, bautizado=titular, **padres), presbitero, '', hoy)
    return valores_simple(N(partida=p, capilla_bautismo=N(nombre='SANTÍSIMA TRINIDAD'), **padres), titular,
                          presbitero, '', hoy)


def catalogo_campos():
    """Campos disponibles por sacramento con su etiqueta y un valor de ejemplo (para el editor)."""
    resultado = {}
    for tipo, campos in CAMPOS_CERTIFICADO.items():
        ejemplo = valores_ejemplo(tipo)
        resultado[tipo] = [{'clave': clave, 'etiqueta': etiqueta, 'ejemplo': ejemplo.get(clave, '')}
                           for clave, etiqueta in campos]
    return resultado
