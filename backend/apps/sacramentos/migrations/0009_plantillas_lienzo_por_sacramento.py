import django.db.models.deletion
from django.db import migrations, models

from apps.sacramentos.domain.plantillas_base import NOMBRES_BASE, TIPOS_PLANTILLA, elementos_base


def convertir_plantillas(apps, schema_editor):
    """
    La plantilla BASE anterior pasa a ser la base de bautismo y se crean las bases de los demás
    sacramentos con sus formatos oficiales. Las plantillas propias existentes (de márgenes) se
    convierten en plantillas de bautismo con el diseño base, para editarlas en el lienzo.
    """
    Plantilla = apps.get_model('sacramentos', 'PlantillaCertificadoModel')
    for p in Plantilla.objects.all():
        p.tipo_sacramento = 'BAUTISMO'
        p.elementos = elementos_base('BAUTISMO')
        if p.es_base:
            p.nombre = NOMBRES_BASE['BAUTISMO']
        p.save()
    for tipo in TIPOS_PLANTILLA:
        if not Plantilla.objects.filter(es_base=True, tipo_sacramento=tipo).exists():
            Plantilla.objects.create(
                nombre=NOMBRES_BASE[tipo], es_base=True, tipo_sacramento=tipo, elementos=elementos_base(tipo),
                descripcion='Formato oficial de la Arquidiócesis de La Paz.',
            )


class Migration(migrations.Migration):
    dependencies = [('sacramentos', '0008_plantilla_certificado_base')]

    operations = [
        migrations.RenameField('capillamodel', 'plantilla_certificado', 'plantilla_bautismo'),
        migrations.AlterField(
            model_name='capillamodel', name='plantilla_bautismo',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='capillas_bautismo', to='sacramentos.plantillacertificadomodel'),
        ),
        migrations.AddField(
            model_name='capillamodel', name='plantilla_matrimonio',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='capillas_matrimonio', to='sacramentos.plantillacertificadomodel'),
        ),
        migrations.AddField(
            model_name='capillamodel', name='plantilla_comunion',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='capillas_comunion', to='sacramentos.plantillacertificadomodel'),
        ),
        migrations.AddField(
            model_name='capillamodel', name='plantilla_confirmacion',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='capillas_confirmacion', to='sacramentos.plantillacertificadomodel'),
        ),
        migrations.AddField(
            model_name='plantillacertificadomodel', name='tipo_sacramento',
            field=models.CharField(choices=[('BAUTISMO', 'Bautismo'), ('MATRIMONIO', 'Matrimonio'),
                                            ('COMUNION', 'Primera Comunión'), ('CONFIRMACION', 'Confirmación')],
                                   default='BAUTISMO', max_length=20),
        ),
        migrations.AddField(
            model_name='plantillacertificadomodel', name='elementos',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AlterField(
            model_name='plantillacertificadomodel', name='es_base',
            field=models.BooleanField(default=False,
                                      help_text='Plantilla por defecto del sacramento; no se edita ni se da de baja'),
        ),
        migrations.RemoveField('plantillacertificadomodel', 'margen_superior_mm'),
        migrations.RemoveField('plantillacertificadomodel', 'margen_inferior_mm'),
        migrations.RemoveField('plantillacertificadomodel', 'margen_izquierdo_mm'),
        migrations.RemoveField('plantillacertificadomodel', 'margen_derecho_mm'),
        migrations.RemoveField('plantillacertificadomodel', 'tamano_titulo'),
        migrations.RemoveField('plantillacertificadomodel', 'tamano_texto'),
        migrations.RemoveField('plantillacertificadomodel', 'interlineado_mm'),
        migrations.RemoveField('plantillacertificadomodel', 'mostrar_titulo'),
        migrations.RemoveField('plantillacertificadomodel', 'texto_legal'),
        migrations.RunPython(convertir_plantillas, migrations.RunPython.noop),
    ]
