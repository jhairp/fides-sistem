"""Importación del libro diario: lectura pura y comando con un Excel pequeño generado en el test (nunca el real)."""
import tempfile
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from importlib import import_module
from io import StringIO
from pathlib import Path
from unittest import TestCase as UnitTestCase

from django.apps import apps
from django.core.management import call_command
from django.test import TestCase
from openpyxl import Workbook

from apps.contabilidad.domain.libro_diario import cantidad, fecha, hora, leer_fila, monto, normalizar
from apps.contabilidad.models import MovimientoContableModel
from apps.liturgia.models import EventoLiturgicoModel, PagoReservaModel, ReservaEventoModel
from apps.liturgia.tests.test_horarios import usuario
from apps.liturgia.tests.utils import catalogo
from apps.sacramentos.models import CapillaModel, ParroquiaModel

plan = import_module('apps.contabilidad.migrations.0002_plan_de_cuentas')
cuentas_tipo = import_module('apps.liturgia.migrations.0012_cuenta_contable_fk')


class LecturaTests(UnitTestCase):
    def test_normalizar_y_tipeos(self):
        for texto in ('Mida de difunto', 'misa dedifunto', 'MISA DE DIFUNTOS'):
            self.assertEqual(normalizar(texto), 'misa de difunto')
        self.assertEqual(normalizar('Misa de fiesta ¡'), 'misa de fiesta')
        self.assertEqual(normalizar('nisa de preste'), 'misa de preste')
        self.assertEqual(normalizar('Donación'), 'donacion')
        self.assertEqual(normalizar('certifucado de bautizo'), 'certificado de bautizo')

    def test_fechas_montos_y_horas(self):
        self.assertEqual(fecha(datetime(2026, 1, 3)), (date(2026, 1, 3), ''))
        self.assertEqual(fecha('11-07-26MISA DE DIFUNTO'), (date(2026, 7, 11), 'MISA DE DIFUNTO'))
        self.assertEqual(fecha('23-07-026')[0], date(2026, 7, 23))
        self.assertEqual(fecha('1-8/3/2026')[0], date(2026, 3, 8))  # rango: último día
        for malo in ('/5/2026', '31-09-26', None, 'Enero '):
            self.assertIsNone(fecha(malo)[0])
        self.assertEqual(monto(datetime(1900, 4, 29)), Decimal('120.00'))  # 120 con formato de fecha
        self.assertEqual(monto(timedelta(days=80)), Decimal('80.00'))
        self.assertEqual([hora(g) for g in ('misa 11:00', 'misa 07;00', 'misa 07:00.', 'misa 1600', '2 bautizos', None)],
                         [time(11), time(7), time(7), time(16), None, None])
        self.assertEqual((cantidad(Decimal('700'), Decimal('350')), cantidad(Decimal('500'), Decimal('350'))), (2, 1))

    def test_filas(self):
        self.assertIsNone(leer_fila('H', 3, ['FECHA', 'DETALLE', 'GLOSA', 'N', 'INGRESO', 'GASTOS']))
        self.assertIsNone(leer_fila('H', 9, ['//', None, None, None, None, None]))
        self.assertTrue(leer_fila('H', 9, [None, 'Colectas', None, None, 100, None]).errores)
        self.assertTrue(leer_fila('H', 9, [datetime(2026, 1, 1), 'x', None, None, 10, 5]).errores)
        f = leer_fila('ENERO 2026', 9, [datetime(2026, 1, 5), 'Misa de preste', 'misa 11:00', 41, 500, None])
        self.assertEqual((f.ref, f.tipo_evento, f.errores), ('ENERO 2026!9', 'MISA_PRESTES_MAYORES', []))


class ComandoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        plan.crear_plan(apps, None)
        p = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        cls.capilla = CapillaModel.objects.create(nombre='SANTUARIO "JESÚS DEL GRAN PODER"', parroquia=p)
        catalogo()  # ofrece los comunes y PRESTES MAYORES en GRAN PODER
        cuentas_tipo.asignar(apps, None)
        cls.admin = usuario('admin', 'ADMINISTRADOR')

    def libro(self, carpeta):
        wb = Workbook()
        wb.remove(wb.active)
        ws = wb.create_sheet('ENERO 2026')
        ws.append(['LIBRO DIARIO'])
        ws.append([])
        ws.append(['FECHA', 'DETALLE', 'GLOSA', 'N° REC/FAC', 'INGRESO', 'GASTOS '])
        filas = [
            [datetime(2026, 1, 5), 'Misa de difunto', 'misa 07:00', 40, 120, None],   # 4  mismo evento que la 5
            [datetime(2026, 1, 5), 'mida de difunto', 'misa 07;00', 41, 120, None],   # 5
            [datetime(2026, 1, 5), 'Misa de salud', 'misa 07:00', 42, 350, None],     # 6  misma celebración
            [datetime(2026, 1, 6), 'Bautismos', None, 43, 700, None],                 # 7  sin hora: estimada, 2 bautizos
            [datetime(2026, 1, 7), 'Misa de preste', 'misa 11:00', 44, 500, None],    # 8
            [datetime(2026, 1, 8), 'Certificado de bautizo', None, 45, 70, None],     # 9  solo ingreso
            [datetime(2026, 1, 9), 'Gastos pastoral', 'Musicos', 'F-1', None, 200],   # 10 egreso
            ['/1/2026', 'Colectas', None, None, 300, None],                           # 11 rechazada
            [None, 'DETALLE', 'GLOSA', None, 'INGRESO', 'GASTOS'],                    # 12 encabezado repetido
        ]
        for f in filas:
            ws.append(f)
        ws['I6'], ws['J6'], ws['K6'] = '1.1.1', 'Misa de difunto', 240
        for r, (nombre, total) in enumerate((('Misa de salud', 350), ('Bautismos', 700), ('Misa de preste', 500),
                                             ('Certificado de bautizo', 70), ('Gastos pastoral', 200)), start=7):
            ws[f'J{r}'], ws[f'K{r}'] = nombre, total
        ws['J13'], ws['K13'] = 'Alcancias', 935  # total escrito a mano, sin filas
        ruta = Path(carpeta) / 'libro.xlsx'
        wb.save(ruta)
        return ruta

    def importar(self, ruta, *extra):
        out = StringIO()
        call_command('importar_libro_diario', '--archivo', str(ruta), '--capilla', 'SANTUARIO JESUS DEL GRAN PODER', '--usuario', 'admin', *extra,
                     stdout=out)
        return out.getvalue()

    def test_importa_idempotente_y_compara(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = self.libro(carpeta)
            self.importar(ruta, '--simular')
            self.assertFalse(MovimientoContableModel.objects.exists())
            salida = self.importar(ruta)
            self.assertTrue((Path(carpeta) / 'libro - rechazadas.csv').exists())
        self.assertIn('rechazadas: 1', salida)
        eventos = EventoLiturgicoModel.objects.filter(legacy_source='LIBRO_DIARIO_2026')
        self.assertEqual(eventos.count(), 3)  # 07:00 (difunto+salud), bautismo, preste
        misa = eventos.get(fecha_hora_inicio__date=date(2026, 1, 5))
        self.assertEqual((misa.reservas.count(), misa.estado), (3, 'CELEBRADO'))
        bautismo = ReservaEventoModel.objects.get(legacy_ref='ENERO 2026!7')
        self.assertEqual((bautismo.cantidad, bautismo.estado, bautismo.monto_total), (2, 'PAGADA', Decimal('700')))
        self.assertIn('HORA ESTIMADA', bautismo.evento.observaciones)
        self.assertEqual(PagoReservaModel.objects.get(legacy_ref='ENERO 2026!8').metodo, 'EFECTIVO')
        movs = MovimientoContableModel.objects.filter(estado='VALIDO')
        self.assertEqual(movs.filter(origen='RESERVA').count(), 5)
        self.assertEqual(movs.get(legacy_ref='ENERO 2026!9').cuenta.codigo, '1.1.11')
        self.assertEqual((movs.get(legacy_ref='ENERO 2026!10').tipo, movs.get(legacy_ref='ENERO 2026!10').cuenta.codigo), ('EGRESO', '2.2.1'))
        self.assertEqual(movs.get(legacy_ref='ENERO 2026!K13').monto, Decimal('935'))
        self.assertIn('Diferencias contra CUENTAS MENSUALES del Excel: 0', salida)
        # Idempotente
        total = movs.count()
        with tempfile.TemporaryDirectory() as carpeta:
            self.assertIn('ya importadas: 7', self.importar(self.libro(carpeta)))
        self.assertEqual(MovimientoContableModel.objects.filter(estado='VALIDO').count(), total)


class LegacyDbDefaultTests(TestCase):
    """Las columnas legacy_* tienen DEFAULT '' en la base: el código que no las conoce (otra rama, o la versión
    anterior durante un despliegue) inserta sin ellas sin violar NOT NULL."""

    def test_columnas_legacy_con_default_en_la_base(self):
        from django.db import connection
        with connection.cursor() as c:
            c.execute("SELECT table_name, column_name, column_default FROM information_schema.columns "
                      "WHERE column_name IN ('legacy_source', 'legacy_ref') AND table_name IN "
                      "('eventos_liturgicos', 'reservas_evento', 'pagos_reserva', 'movimientos_contables')")
            filas = c.fetchall()
        self.assertEqual(len(filas), 8)
        for tabla, columna, defecto in filas:
            self.assertIsNotNone(defecto, f'{tabla}.{columna} sin DEFAULT')
