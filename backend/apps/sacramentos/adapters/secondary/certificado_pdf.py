"""
Adaptador secundario: certificados sacramentales en PDF con reportlab.

Dibuja los elementos de la plantilla (lienzo en mm, ver domain/plantillas_base.py) sobre una
hoja A4 con los valores de la partida. Los elementos marcados `imprimir: False` son guías (el
texto que ya trae impreso la hoja membretada) y solo se dibujan si se pide `guias=True`
(vista previa de la plantilla), en gris.

Entrada: {'titulo', 'elementos', 'valores', 'guias'}
La posición `y` de un texto es el borde superior de su caja; la línea base queda a un
tamaño de letra más abajo, igual que en el editor del navegador.
"""
import io
from datetime import date
from typing import Any, Dict

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from apps.sacramentos.ports.pdf_generator_port import PDFGeneratorPort

MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
         'septiembre', 'octubre', 'noviembre', 'diciembre']

PT_A_MM = 25.4 / 72
INTERLINEA = 1.2  # alto de línea respecto al tamaño de letra (igual que en el editor)
TAMANO_MINIMO_ALTO = 6  # pt: por debajo de esto una nota larga ya no se lee
GRIS_GUIA = (0.62, 0.66, 0.72)


def fecha_larga(valor) -> str:
    if not valor:
        return ''
    if isinstance(valor, str):
        valor = date.fromisoformat(valor)
    return f"{valor.day:02d} de {MESES[valor.month - 1].capitalize()} de {valor.year}"


def nombre_fuente(fuente: str, negrita: bool, cursiva: bool) -> str:
    if fuente == 'Times':
        if negrita and cursiva:
            return 'Times-BoldItalic'
        return 'Times-Bold' if negrita else ('Times-Italic' if cursiva else 'Times-Roman')
    if negrita and cursiva:
        return 'Helvetica-BoldOblique'
    return 'Helvetica-Bold' if negrita else ('Helvetica-Oblique' if cursiva else 'Helvetica')


def _num(valor, defecto=0.0) -> float:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return defecto


class ReportLabCertificadoGenerator(PDFGeneratorPort):
    def generar_certificado_pdf(self, d: Dict[str, Any]) -> bytes:
        _, alto = A4
        valores = d.get('valores') or {}
        guias = bool(d.get('guias'))

        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        c.setTitle((d.get('titulo') or 'Certificado').title())

        for e in d.get('elementos') or []:
            es_guia = e.get('imprimir') is False
            if es_guia and not guias:
                continue
            color = GRIS_GUIA if es_guia else (0, 0, 0)
            c.setFillColorRGB(*color)
            c.setStrokeColorRGB(*color)
            x = _num(e.get('x')) * mm
            y_top = alto - _num(e.get('y')) * mm
            ancho = max(0.0, _num(e.get('ancho'))) * mm

            if e.get('tipo') == 'linea':
                c.setLineWidth(max(0.1, _num(e.get('grosor'), 0.5)))
                c.setDash(1, 2) if e.get('punteada') else c.setDash()
                c.line(x, y_top, x + ancho, y_top)
                c.setDash()
                continue

            tam = max(4.0, _num(e.get('tamano'), 11))
            fuente = nombre_fuente(e.get('fuente') or 'Helvetica', bool(e.get('negrita')), bool(e.get('cursiva')))
            if e.get('tipo') == 'campo':
                etiqueta = (e.get('etiqueta') or '').strip()
                valor = '' if valores.get(e.get('campo')) is None else str(valores.get(e.get('campo')))
                fuente_et = nombre_fuente(e.get('fuente') or 'Helvetica', e.get('etiqueta_negrita', True) is not False,
                                          bool(e.get('cursiva')))
            else:
                etiqueta, valor, fuente_et = '', str(e.get('texto') or ''), fuente
            if e.get('ajustar') and ancho > 0:
                tam = self._tamano_que_cabe(c, ancho, tam, f'{etiqueta} ' if etiqueta else '', fuente_et, valor, fuente)
            alto_max = _num(e.get('alto')) * mm
            if e.get('tipo') == 'campo' and alto_max > 0 and ancho > 0:
                tam = self._tamano_en_alto(c, ancho, alto_max, tam, f'{etiqueta} ' if etiqueta else '', fuente_et, valor, fuente)
            self._texto(c, x, y_top, ancho, tam, etiqueta, fuente_et, valor, fuente, e.get('alineacion') or 'izquierda')

        c.showPage()
        c.save()
        return buf.getvalue()

    @staticmethod
    def _tamano_que_cabe(c, ancho, tam, prefijo, fuente_et, valor, fuente):
        while tam > 5 and c.stringWidth(prefijo, fuente_et, tam) + c.stringWidth(valor, fuente, tam) > ancho:
            tam -= 0.25
        return tam

    @staticmethod
    def _lineas(c, ancho, tam, prefijo, fuente_et, valor, fuente):
        disponible = max(10.0, ancho - c.stringWidth(prefijo, fuente_et, tam))
        return simpleSplit(valor, fuente, tam, disponible) or ['']

    @classmethod
    def _tamano_en_alto(cls, c, ancho, alto, tam, prefijo, fuente_et, valor, fuente):
        """Reduce la letra hasta que todas las líneas quepan en `alto` (pt)."""
        while (tam > TAMANO_MINIMO_ALTO
               and len(cls._lineas(c, ancho, tam, prefijo, fuente_et, valor, fuente)) * tam * INTERLINEA > alto):
            tam = max(TAMANO_MINIMO_ALTO, tam - 0.25)
        return tam

    @classmethod
    def _texto(cls, c, x, y_top, ancho, tam, etiqueta, fuente_et, valor, fuente, alineacion):
        """Etiqueta (opcional) + valor en una línea; con caja (ancho) el valor se ajusta en varias líneas."""
        paso = tam * INTERLINEA
        base = y_top - tam  # línea base de la primera línea
        prefijo = f'{etiqueta} ' if etiqueta else ''
        ancho_prefijo = c.stringWidth(prefijo, fuente_et, tam)

        if ancho > 0:
            lineas = cls._lineas(c, ancho, tam, prefijo, fuente_et, valor, fuente)
        else:
            lineas = [valor]

        for i, texto in enumerate(lineas):
            ancho_linea = c.stringWidth(texto, fuente, tam) + (ancho_prefijo if i == 0 else 0)
            if ancho > 0 and alineacion == 'centro':
                inicio = x + (ancho - ancho_linea) / 2
            elif ancho > 0 and alineacion == 'derecha':
                inicio = x + ancho - ancho_linea
            else:
                inicio = x + (ancho_prefijo if i > 0 else 0)
            if i == 0 and prefijo:
                c.setFont(fuente_et, tam)
                c.drawString(inicio, base, prefijo)
                inicio += ancho_prefijo
            if texto:
                c.setFont(fuente, tam)
                c.drawString(inicio, base, texto)
            base -= paso
