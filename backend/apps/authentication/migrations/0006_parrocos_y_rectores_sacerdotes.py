"""
Párrocos y rectores también son sacerdotes: su persona queda como sacerdote propio de la parroquia de su primera
capilla, si aún no lo es de ninguna (decisión 2026-12-24). Conservan sus capillas.
"""
from django.db import migrations


def conectar(apps, schema_editor):
    User = apps.get_model('authentication', 'User')
    Vinculo = apps.get_model('sacramentos', 'SacerdoteParroquiaModel')
    for user in User.objects.filter(groups__name__in=['PARROCO', 'RECTOR'], persona__isnull=False).distinct():
        capilla = user.capillas.filter(parroquia__isnull=False).order_by('nombre').first()
        if not capilla:
            continue
        if not Vinculo.objects.filter(persona_id=user.persona_id, vinculo='PROPIO', estado='ACTIVO').exists():
            Vinculo.objects.update_or_create(persona_id=user.persona_id, parroquia_id=capilla.parroquia_id,
                                             defaults={'vinculo': 'PROPIO', 'estado': 'ACTIVO'})
        user.persona.tipo_persona = 'SACERDOTE'
        user.persona.save(update_fields=['tipo_persona'])


class Migration(migrations.Migration):

    dependencies = [("authentication", "0005_sacerdotes_a_su_parroquia")]

    operations = [migrations.RunPython(conectar, migrations.RunPython.noop)]
