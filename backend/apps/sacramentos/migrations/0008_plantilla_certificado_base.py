from django.db import migrations

TEXTO_LEGAL = (
    "Los datos que anteceden son copia fiel y auténtica del original de referencia. El presente "
    "Certificado Oficial De La Iglesia Católica sólo certifica que la persona citada es su feligrés "
    "(c.877). Los datos del lugar, fecha de nacimiento y filiación, conforme a la Ley Boliviana "
    "desde el año 1940 corresponde a la citada Oficial del Registro Civil (Código Civil Art. 1526)"
)


def crear_base(apps, schema_editor):
    """Plantilla base = formato que ya se imprimía; la usan todas las capillas sin plantilla propia."""
    Plantilla = apps.get_model('sacramentos', 'PlantillaCertificadoModel')
    if not Plantilla.objects.filter(es_base=True).exists():
        Plantilla.objects.create(
            nombre='BASE', es_base=True, texto_legal=TEXTO_LEGAL,
            descripcion='Formato estándar para la hoja membretada de la Arquidiócesis de La Paz.',
        )


class Migration(migrations.Migration):
    dependencies = [('sacramentos', '0007_sacramentos_comunion_confirmacion_plantillas')]
    operations = [migrations.RunPython(crear_base, migrations.RunPython.noop)]
