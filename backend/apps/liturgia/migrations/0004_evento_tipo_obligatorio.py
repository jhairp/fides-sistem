import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """Tras mapear los eventos (0003): se quita el campo `tipo` fijo y la FK pasa a obligatoria."""

    dependencies = [
        ('liturgia', '0003_catalogo_inicial_tipos_evento'),
    ]

    operations = [
        # Con default, al revertir la columna se puede reponer en filas existentes (0003 la rellena luego)
        migrations.AlterField(
            model_name='eventoliturgicomodel',
            name='tipo',
            field=models.CharField(default='OTRO', max_length=30),
        ),
        migrations.RemoveField(
            model_name='eventoliturgicomodel',
            name='tipo',
        ),
        migrations.AlterField(
            model_name='eventoliturgicomodel',
            name='tipo_evento_capilla',
            field=models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='eventos', to='liturgia.tipoeventocapillamodel'),
        ),
    ]
