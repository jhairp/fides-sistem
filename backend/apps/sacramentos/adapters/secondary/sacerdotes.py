"""
Consultas del vínculo sacerdote-parroquia. Las capillas de una parroquia comparten sus sacerdotes.
El estado de la persona (ACTIVO, INACTIVO, FALLECIDO) no limita los registros sacramentales: solo el ACTIVO recibe eventos.
"""
from collections import Counter, defaultdict

from django.db.models import Count

from apps.sacramentos.domain.sacerdotes import INVITADO, PROPIO, nombre_comparable
from .models import CapillaModel, PersonaModel, SacerdoteParroquiaModel


def vinculos_de_capilla(capilla_id):
    """
    {persona_id (str): vínculo} de la parroquia de la capilla. None = la capilla no tiene parroquia
    y no hay con qué filtrar: vale cualquier sacerdote.
    """
    parroquia_id = CapillaModel.objects.filter(pk=capilla_id).values_list('parroquia_id', flat=True).first()
    if parroquia_id is None:
        return None
    return {str(p): v for p, v in SacerdoteParroquiaModel.objects.filter(parroquia_id=parroquia_id, estado='ACTIVO')
            .values_list('persona_id', 'vinculo')}


def sacerdotes_de_capilla(capilla_id):
    """[(PersonaModel, vínculo)] que se pueden elegir en la capilla, por nombre."""
    vinculos = vinculos_de_capilla(capilla_id)
    qs = PersonaModel.objects.filter(tipo_persona='SACERDOTE').order_by('nombres', 'apellido_paterno')
    if vinculos is not None:
        qs = qs.filter(pk__in=vinculos)
    return [(p, vinculos[str(p.pk)] if vinculos is not None else PROPIO) for p in qs]


def vinculo_sacerdote(capilla_id, persona_id):
    """Vínculo del sacerdote con la parroquia de la capilla, o None si no está enlazado (o no es sacerdote)."""
    if not PersonaModel.objects.filter(pk=persona_id, tipo_persona='SACERDOTE').exists():
        return None
    vinculos = vinculos_de_capilla(capilla_id)
    return PROPIO if vinculos is None else vinculos.get(str(persona_id))


def existe_sacerdote(nombre):
    """¿Hay otro sacerdote registrado con ese nombre completo (en cualquier parroquia)?"""
    buscado = nombre_comparable(nombre)
    return any(nombre_comparable(str(p)) == buscado
               for p in PersonaModel.objects.filter(tipo_persona='SACERDOTE'))


def enlazar_segun_partidas(Partida, Vinculo):
    """
    Enlaza a los sacerdotes que aún no tienen parroquia con las de las partidas donde figuran:
    propio de la que más los nombra e invitado en las demás. Recibe los modelos porque también la usa una migración.
    """
    usos = defaultdict(Counter)
    for campo in ('sacerdote_celebrante', 'sacerdote_certificador'):
        filas = (Partida.objects.filter(**{f'{campo}__tipo_persona': 'SACERDOTE', 'libro__capilla__parroquia__isnull': False})
                 .order_by().values_list(f'{campo}_id', 'libro__capilla__parroquia_id').annotate(n=Count('id')))
        for persona, parroquia, n in filas:
            usos[persona][parroquia] += n
    enlazados = set(Vinculo.objects.values_list('persona_id', flat=True))
    nuevos = [Vinculo(persona_id=persona, parroquia_id=parroquia, vinculo=INVITADO if i else PROPIO)
              for persona, cuenta in usos.items() if persona not in enlazados
              for i, (parroquia, _) in enumerate(cuenta.most_common())]
    Vinculo.objects.bulk_create(nuevos)
    return len(nuevos)
