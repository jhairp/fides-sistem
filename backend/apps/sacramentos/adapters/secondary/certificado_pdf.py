"""
Adaptador secundario: certificado de bautismo en PDF con reportlab.
Imprime solo el cuerpo del certificado sobre la hoja membretada (el encabezado de la
Arquidiócesis, el Nº y el pie legal ya vienen impresos en el papel).
Márgenes ajustables por entorno para calzar con el membrete:
CERT_MARGEN_SUPERIOR_MM, CERT_MARGEN_INFERIOR_MM, CERT_MARGEN_IZQUIERDO_MM.
"""
import io
import os
from datetime import date
from typing import Any, Dict

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from apps.sacramentos.ports.pdf_generator_port import PDFGeneratorPort

MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
         'septiembre', 'octubre', 'noviembre', 'diciembre']

TEXTO_LEGAL = (
    "Los datos que anteceden son copia fiel y auténtica del original de referencia. El presente "
    "Certificado Oficial De La Iglesia Católica sólo certifica que la persona citada es su feligrés "
    "(c.877). Los datos del lugar, fecha de nacimiento y filiación, conforme a la Ley Boliviana "
    "desde el año 1940 corresponde a la citada Oficial del Registro Civil (Código Civil Art. 1526)"
)


def fecha_larga(valor) -> str:
    if not valor:
        return ''
    if isinstance(valor, str):
        valor = date.fromisoformat(valor)
    return f"{valor.day:02d} de {MESES[valor.month - 1].capitalize()} de {valor.year}"


def _mm_env(nombre: str, defecto: float) -> float:
    try:
        return float(os.getenv(nombre, defecto))
    except ValueError:
        return defecto


class ReportLabCertificadoGenerator(PDFGeneratorPort):
    def generar_certificado_pdf(self, d: Dict[str, Any]) -> bytes:
        ancho, alto = A4
        sup = _mm_env('CERT_MARGEN_SUPERIOR_MM', 38) * mm
        inf = _mm_env('CERT_MARGEN_INFERIOR_MM', 55) * mm
        izq = _mm_env('CERT_MARGEN_IZQUIERDO_MM', 25) * mm
        der = ancho - 25 * mm
        util = der - izq

        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        c.setTitle('Certificado de Bautismo')
        y = alto - sup

        c.setFont('Helvetica-Bold', 20)
        c.drawCentredString(ancho / 2, y, 'CERTIFICADO OFICIAL DE BAUTISMO')
        # 22 líneas de cuerpo entre el título y el margen inferior
        paso = max(7 * mm, min(9.5 * mm, (y - inf - 40 * mm) / 22))
        y -= paso * 1.6

        def campo(etiqueta, valor, x=izq, size=11):
            c.setFont('Helvetica-Bold', size)
            c.drawString(x, y, etiqueta)
            c.setFont('Helvetica', size)
            c.drawString(x + c.stringWidth(etiqueta, 'Helvetica-Bold', size) + 2 * mm, y, str(valor or ''))

        campo('IGLESIA PARROQUIAL DE:', d.get('capilla', ''))
        y -= paso
        campo('El Suscrito Presbítero:', d.get('presbitero', ''))
        y -= paso
        campo('CERTIFICA:', '')
        y -= paso
        campo('Que en el libro:', d.get('libro', ''))
        campo('De Bautismo De Este Archivo Parroquial, Página:', d.get('folio', ''), x=izq + 45 * mm)
        y -= paso
        campo('Número:', d.get('partida', ''))
        c.setFont('Helvetica-Bold', 11)
        c.drawString(izq + 45 * mm, y, 'se halla inscrita la partida bautismal de:')
        y -= paso * 1.2

        c.setFont('Helvetica-Bold', 13)
        c.drawCentredString(ancho / 2, y, d.get('bautizado', ''))
        c.line(izq + 15 * mm, y - 2.5 * mm, der, y - 2.5 * mm)
        c.setFont('Helvetica', 8)
        c.drawCentredString(ancho / 2, y - 6.5 * mm, 'Apellidos y Nombres')
        y -= paso * 1.6

        for etiqueta, clave in (
            ('Fecha de bautismo:', 'fecha_bautismo'),
            ('Lugar de nacimiento:', 'lugar_nacimiento'),
            ('Fecha de nacimiento:', 'fecha_nacimiento'),
            ('Padre:', 'padre'),
            ('Madre:', 'madre'),
            ('Padrino:', 'padrino'),
            ('Madrina:', 'madrina'),
        ):
            campo(etiqueta, d.get(clave, ''))
            y -= paso

        campo('Oficialía de registro civil:', d.get('rc_oficialia', ''))
        campo('libro:', d.get('rc_libro', ''), x=izq + 85 * mm)
        campo('partida:', d.get('rc_partida', ''), x=izq + 125 * mm)
        y -= paso
        campo('Certifica:', d.get('certificador', ''))
        y -= paso

        c.setFont('Helvetica-Bold', 11)
        etiqueta = 'Notas marginales:'
        c.drawString(izq, y, etiqueta)
        x_notas = izq + c.stringWidth(etiqueta, 'Helvetica-Bold', 11) + 2 * mm
        c.setFont('Helvetica', 10)
        for linea in simpleSplit(d.get('notas') or 'NINGUNO.', 'Helvetica', 10, der - x_notas):
            c.drawString(x_notas, y, linea)
            y -= 4.8 * mm
        y -= 2 * mm

        c.setFont('Helvetica', 9)
        for linea in simpleSplit(TEXTO_LEGAL, 'Helvetica', 9, util - 10 * mm):
            c.drawString(izq + 5 * mm, y, linea)
            y -= 4.2 * mm
        y -= paso * 0.8

        c.setFont('Helvetica-Bold', 13)
        c.drawString(izq, y, f"{d.get('ciudad', 'La Paz')}, {fecha_larga(d.get('fecha_emision') or date.today())}")

        # Espacio de firma a la derecha, sobre el margen inferior
        y_firma = max(inf + 4 * mm, y - 14 * mm)
        c.line(der - 70 * mm, y_firma, der, y_firma)
        c.setFont('Helvetica', 8)
        c.drawCentredString(der - 35 * mm, y_firma - 4 * mm, d.get('presbitero', ''))

        c.showPage()
        c.save()
        return buf.getvalue()
