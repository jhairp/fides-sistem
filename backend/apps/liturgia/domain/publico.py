"""
Calendario público (feligreses y visitantes sin sesión): qué capillas se publican. Python puro, sin Django.

Una capilla aparece en el calendario público solo si está completa: ACTIVA, propia (no importada de Access), con
WhatsApp (las reservas por WhatsApp van a ese número), teléfono, dirección o ubicación en el mapa, y al menos un
PÁRROCO o RECTOR activo asignado (el SACERDOTE pertenece a la parroquia y no atiende las solicitudes de una capilla).
"""
ROLES_CLERO = ('PARROCO', 'RECTOR')


def horas_de_misa(franjas) -> list[list[str]]:
    """
    Horas en punto en que puede empezar una misa, por día (0 = lunes … 6 = domingo).
    franjas: (dia, hora_inicio, hora_fin, clase). Se ofrecen las de ATENCION con 1 hora completa por delante,
    sin chocar con un DESCANSO; las OCASIONAL son solo del personal.
    """
    minutos = lambda h: h.hour * 60 + h.minute  # noqa: E731
    dias = [set() for _ in range(7)]
    for dia, inicio, fin, clase in franjas:
        if clase == 'ATENCION':
            dias[dia].update(h for h in range(24) if minutos(inicio) <= h * 60 and h * 60 + 60 <= minutos(fin))
    for dia, inicio, fin, clase in franjas:
        if clase == 'DESCANSO':
            dias[dia] = {h for h in dias[dia] if h * 60 + 60 <= minutos(inicio) or h * 60 >= minutos(fin)}
    return [[f'{h:02d}:00' for h in sorted(horas)] for horas in dias]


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
        falta.append('UN PÁRROCO O RECTOR ASIGNADO')
    return falta
