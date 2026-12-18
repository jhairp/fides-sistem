"""Ayudas de prueba: catálogo de tipos de evento en la base temporal de tests."""
from importlib import import_module

from django.apps import apps

from apps.liturgia.adapters.secondary.repositories import ofrecer_tipos_comunes
from apps.liturgia.models import TipoEventoCapillaModel

migracion_catalogo = import_module('apps.liturgia.migrations.0003_catalogo_inicial_tipos_evento')


def catalogo():
    """Crea (idempotente) el catálogo inicial y su oferta en las capillas existentes, como la migración 0003."""
    migracion_catalogo.crear_catalogo(apps, None)


def oferta(capilla, codigo):
    """Id (str) de la oferta del tipo `codigo` en la capilla (objeto o id); ofrece los comunes si faltan."""
    capilla_id = getattr(capilla, 'id', capilla)
    if not TipoEventoCapillaModel.objects.filter(capilla_id=capilla_id).exists():
        from apps.sacramentos.models import CapillaModel
        ofrecer_tipos_comunes(CapillaModel.objects.get(pk=capilla_id))
    return str(TipoEventoCapillaModel.objects.get(capilla_id=capilla_id, tipo_evento__codigo=codigo).id)
