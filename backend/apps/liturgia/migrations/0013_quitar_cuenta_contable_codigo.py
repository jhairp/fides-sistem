from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [('liturgia', '0012_cuenta_contable_fk')]

    operations = [
        migrations.RemoveField(model_name='tipoeventomodel', name='cuenta_contable_codigo'),
    ]
