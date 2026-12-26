"""
Todos los certificados de Santísima Trinidad (sede) y del Santuario Jesús del Gran Poder cuestan 70 Bs (decisión de
Jhair, 2026-12-26). Las impresiones ya cobradas conservan su monto. Sin efecto si la capilla no existe.
"""
from django.db import migrations, models

PRECIO = 70
# Tipo de certificado -> cuenta de ingreso de los precios nuevos (None = 1.1.14 Donación)
CUENTAS = {'BAUTISMO': '1.1.11', 'MATRIMONIO': '1.1.12', 'COMUNION': None, 'CONFIRMACION': None}


def aplicar(apps, schema_editor):
    Capilla = apps.get_model('sacramentos', 'CapillaModel')
    Precio = apps.get_model('sacramentos', 'PrecioCertificadoModel')
    Cuenta = apps.get_model('contabilidad', 'CuentaContableModel')
    propias = Capilla.objects.filter(models.Q(legacy_source__isnull=True) | models.Q(legacy_source=''))
    for capilla in propias.filter(models.Q(nombre__icontains='GRAN PODER')
                                  | models.Q(nombre__icontains='TRINIDAD', es_sede_principal=True)):
        for tipo, codigo in CUENTAS.items():
            # Una fila existente conserva su cuenta: puede haberse cambiado desde la pantalla
            fila, _ = Precio.objects.get_or_create(capilla=capilla, tipo_sacramento=tipo, defaults={
                'precio': PRECIO, 'cuenta_contable': Cuenta.objects.filter(codigo=codigo).first() if codigo else None})
            fila.precio, fila.estado = PRECIO, 'ACTIVO'
            fila.save()


class Migration(migrations.Migration):

    dependencies = [
        ('sacramentos', '0016_fotos_capilla'),
    ]

    operations = [
        # Al revertir se conservan los precios: se editan en Precios de certificados
        migrations.RunPython(aplicar, migrations.RunPython.noop),
    ]
