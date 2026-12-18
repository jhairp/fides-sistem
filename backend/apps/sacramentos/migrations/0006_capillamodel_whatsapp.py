from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sacramentos', '0005_nota_interna_pais_provincia'),
    ]

    operations = [
        migrations.AddField(
            model_name='capillamodel',
            name='whatsapp',
            field=models.CharField(blank=True, help_text='Número internacional sin + ni espacios, ej. 591XXXXXXXX', max_length=20, null=True),
        ),
    ]
