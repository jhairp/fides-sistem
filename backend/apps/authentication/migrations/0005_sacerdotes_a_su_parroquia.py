"""
Las cuentas SACERDOTE dejan de tener capillas: pertenecen a la parroquia (decisión 2026-12-24).
Quien aún no es sacerdote propio de una parroquia queda como propio de la parroquia de su primera capilla.
"""
from django.db import migrations


def conectar(apps, schema_editor):
    User = apps.get_model('authentication', 'User')
    Vinculo = apps.get_model('sacramentos', 'SacerdoteParroquiaModel')
    for user in User.objects.filter(groups__name='SACERDOTE', persona__isnull=False):
        capilla = user.capillas.filter(parroquia__isnull=False).order_by('nombre').first()
        propio = Vinculo.objects.filter(persona_id=user.persona_id, vinculo='PROPIO', estado='ACTIVO').exists()
        if not propio and not capilla:
            continue
        if not propio:
            Vinculo.objects.update_or_create(persona_id=user.persona_id, parroquia_id=capilla.parroquia_id,
                                             defaults={'vinculo': 'PROPIO', 'estado': 'ACTIVO'})
        user.persona.tipo_persona = 'SACERDOTE'
        user.persona.save(update_fields=['tipo_persona'])
        user.capillas.clear()


class Migration(migrations.Migration):

    dependencies = [
        ("authentication", "0004_remove_user_capilla_asignada_user_capillas"),
        ("sacramentos", "0015_enlazar_sacerdotes_segun_partidas"),
    ]

    operations = [migrations.RunPython(conectar, migrations.RunPython.noop)]
