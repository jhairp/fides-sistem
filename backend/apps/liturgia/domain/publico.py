"""
Calendario público (feligreses y visitantes sin sesión): qué capillas se publican. Python puro, sin Django.

Una capilla aparece en el calendario público solo si está completa: ACTIVA, propia (no importada de Access), con
WhatsApp (las reservas por WhatsApp van a ese número), teléfono, dirección o ubicación en el mapa, y al menos un
PÁRROCO, RECTOR o SACERDOTE activo asignado.
"""
ROLES_CLERO = ('PARROCO', 'RECTOR', 'SACERDOTE')


def faltantes_calendario(capilla: dict) -> list[str]:
    """capilla: {estado, legacy_source, whatsapp, telefono, direccion, coordenadas_gps, clero (int)}. [] = se publica."""
    vacio = lambda campo: not str(capilla.get(campo) or '').strip()  # noqa: E731
    falta = []
    if capilla.get('legacy_source'):
        return ['ES UNA PARROQUIA EXTERNA IMPORTADA']
    if capilla.get('estado') != 'ACTIVA':
        falta.append('ESTAR ACTIVA')
    if vacio('whatsapp'):
        falta.append('WHATSAPP')
    if vacio('telefono'):
        falta.append('TELÉFONO')
    if vacio('direccion') and vacio('coordenadas_gps'):
        falta.append('DIRECCIÓN O UBICACIÓN')
    if not capilla.get('clero'):
        falta.append('UN PÁRROCO, RECTOR O SACERDOTE ASIGNADO')
    return falta
