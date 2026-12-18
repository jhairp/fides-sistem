import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """Esquema del catálogo de tipos de evento; el evento recibe la FK (nullable hasta mapear los datos en 0003)."""

    dependencies = [
        ('liturgia', '0001_initial'),
        ('sacramentos', '0006_capillamodel_whatsapp'),
    ]

    operations = [
        migrations.CreateModel(
            name='TipoEventoModel',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='Fecha y hora de creación del registro')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='Fecha y hora de última modificación')),
                ('codigo', models.CharField(help_text='Identificador estable, ej. MISA_DIFUNTO', max_length=40, unique=True)),
                ('nombre', models.CharField(max_length=120)),
                ('categoria', models.CharField(choices=[('MISA', 'Misa'), ('SACRAMENTO', 'Sacramento'), ('BENDICION', 'Bendicion'), ('OTRO', 'Otro')], default='MISA', max_length=20)),
                ('es_comun', models.BooleanField(default=True, help_text='Común: se ofrece en todas las capillas. Específico: solo donde se habilite')),
                ('duracion_minutos', models.PositiveIntegerField(default=60)),
                ('admite_varias_intenciones', models.BooleanField(default=False, help_text='Varias intenciones en el mismo horario (sin cupo máximo)')),
                ('precio_base', models.DecimalField(decimal_places=2, default=0, help_text='Precio en Bs con que se ofrece al habilitarlo en una capilla', max_digits=10)),
                ('cuenta_contable_codigo', models.CharField(blank=True, default='', max_length=20)),
                ('estado', models.CharField(choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')], default='ACTIVO', max_length=20)),
            ],
            options={
                'verbose_name': 'Tipo de Evento',
                'verbose_name_plural': 'Tipos de Evento',
                'db_table': 'tipos_evento',
                'ordering': ['nombre'],
            },
        ),
        migrations.CreateModel(
            name='TipoEventoCapillaModel',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='Fecha y hora de creación del registro')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='Fecha y hora de última modificación')),
                ('precio', models.DecimalField(decimal_places=2, default=0, help_text='Bs', max_digits=10)),
                ('duracion_minutos', models.PositiveIntegerField(blank=True, help_text='Vacío = la del tipo', null=True)),
                ('estado', models.CharField(choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')], default='ACTIVO', max_length=20)),
                ('capilla', models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='tipos_evento', to='sacramentos.capillamodel')),
                ('tipo_evento', models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='capillas', to='liturgia.tipoeventomodel')),
            ],
            options={
                'verbose_name': 'Tipo de Evento por Capilla',
                'verbose_name_plural': 'Tipos de Evento por Capilla',
                'db_table': 'tipos_evento_capilla',
                'ordering': ['tipo_evento__nombre'],
                'constraints': [models.UniqueConstraint(fields=('capilla', 'tipo_evento'), name='uq_tipo_evento_capilla')],
            },
        ),
        migrations.AddField(
            model_name='eventoliturgicomodel',
            name='tipo_evento_capilla',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.RESTRICT, related_name='eventos', to='liturgia.tipoeventocapillamodel'),
        ),
    ]
