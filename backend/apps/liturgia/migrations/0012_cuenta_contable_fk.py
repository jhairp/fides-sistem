"""Tipo de evento -> cuenta de ingreso. Los tipos sin cuenta (MISA, ACCIÓN DE GRACIAS...) quedan vacíos: su
ingreso va a 1.1.14 Donación hasta que el administrador les asigne una."""
import django.db.models.deletion
from django.db import migrations, models

CUENTA_POR_TIPO = {
    'MISA_DIFUNTO': '1.1.1', 'MISA_FIESTA': '1.1.2', 'MISA_SALUD': '1.1.3', 'MISA_PRESTES_MAYORES': '1.1.4',
    'BAUTISMO': '1.1.6', 'MATRIMONIO': '1.1.7',
}


def asignar(apps, schema_editor):
    Tipo = apps.get_model('liturgia', 'TipoEventoModel')
    Cuenta = apps.get_model('contabilidad', 'CuentaContableModel')
    cuentas = {c.codigo: c for c in Cuenta.objects.all()}
    for t in Tipo.objects.all():
        cuenta = cuentas.get(getattr(t, 'cuenta_contable_codigo', '')) or cuentas.get(CUENTA_POR_TIPO.get(t.codigo, ''))
        if cuenta:
            t.cuenta_contable = cuenta
            t.save(update_fields=['cuenta_contable'])


def revertir(apps, schema_editor):
    Tipo = apps.get_model('liturgia', 'TipoEventoModel')
    for t in Tipo.objects.exclude(cuenta_contable=None).select_related('cuenta_contable'):
        t.cuenta_contable_codigo = t.cuenta_contable.codigo
        t.save(update_fields=['cuenta_contable_codigo'])


class Migration(migrations.Migration):

    dependencies = [
        ('contabilidad', '0002_plan_de_cuentas'),
        ('liturgia', '0011_motivo_cancelacion'),
    ]

    operations = [
        migrations.AddField(
            model_name='tipoeventomodel',
            name='cuenta_contable',
            field=models.ForeignKey(blank=True, help_text='Cuenta de ingreso; vacía = 1.1.14 Donación', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='tipos_evento', to='contabilidad.cuentacontablemodel'),
        ),
        migrations.RunPython(asignar, revertir),
    ]
