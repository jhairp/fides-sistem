"""
Ingreso automático al imprimir un certificado: origen CERTIFICADO y vínculo con la impresión
(un ingreso válido por impresión).
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("contabilidad", "0004_legacy_db_default"),
        ("liturgia", "0015_legacy_db_default"),
        ("sacramentos", "0009_plantillas_lienzo_por_sacramento"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="movimientocontablemodel",
            name="impresion_certificado",
            field=models.ForeignKey(
                blank=True,
                help_text="Certificado impreso que generó este ingreso",
                null=True,
                on_delete=django.db.models.deletion.RESTRICT,
                related_name="movimientos_contables",
                to="sacramentos.impresioncertificadomodel",
            ),
        ),
        migrations.AlterField(
            model_name="movimientocontablemodel",
            name="origen",
            field=models.CharField(
                choices=[
                    ("RESERVA", "Reserva"),
                    ("MANUAL", "Manual"),
                    ("IMPORTACION", "Importacion"),
                    ("CERTIFICADO", "Certificado"),
                ],
                default="MANUAL",
                max_length=12,
            ),
        ),
        migrations.AddConstraint(
            model_name="movimientocontablemodel",
            constraint=models.UniqueConstraint(
                condition=models.Q(("estado", "VALIDO")),
                fields=("impresion_certificado",),
                name="uq_ingreso_valido_por_certificado",
            ),
        ),
        ]
