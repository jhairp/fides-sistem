"""Contabilidad: reglas, ingreso automático de reservas, cierre mensual, permisos e informes. Base temporal de tests."""
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from importlib import import_module
from io import StringIO
from unittest import TestCase as UnitTestCase

from django.apps import apps
from django.core.management import call_command
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.contabilidad.adapters.secondary.repositories import NotificadorContableDjango
from apps.contabilidad.domain.contabilidad import ContabilidadError, MesCerradoError, cuentas_mensuales, validar_movimiento
from apps.contabilidad.models import CuentaContableModel, MovimientoContableModel
from apps.liturgia.models import TipoEventoModel
from apps.liturgia.tests.test_horarios import dia_libre, usuario
from apps.liturgia.tests.utils import catalogo, oferta
from apps.sacramentos.models import CapillaModel, ParroquiaModel

MOV = '/api/contabilidad/movimientos/'
CIERRES = '/api/contabilidad/cierres/'
RESERVAS = '/api/liturgia/reservas/'
plan = import_module('apps.contabilidad.migrations.0002_plan_de_cuentas')
cuentas_tipo = import_module('apps.liturgia.migrations.0012_cuenta_contable_fk')


def mes_anterior():
    return (timezone.localdate().replace(day=1) - timedelta(days=1)).replace(day=1)


class DominioTests(UnitTestCase):
    def test_validaciones(self):
        activa = {'estado': 'ACTIVA'}
        hoy = date(2026, 5, 10)
        for args in ((Decimal('0'), activa, hoy), (Decimal('5'), None, hoy), (Decimal('5'), {'estado': 'INACTIVA'}, hoy),
                     (Decimal('5'), activa, date(2026, 5, 11))):
            with self.assertRaises(ContabilidadError):
                validar_movimiento(*args, hoy, False)
        with self.assertRaises(MesCerradoError):
            validar_movimiento(Decimal('5'), activa, hoy, hoy, True)

    def test_cuentas_mensuales(self):
        cuentas = [{'id': 1, 'codigo': '1.1.1', 'nombre': 'A', 'tipo': 'INGRESO', 'grupo': 'INGRESOS_GENERALES'},
                   {'id': 2, 'codigo': '1.1.2', 'nombre': 'B', 'tipo': 'INGRESO', 'grupo': 'INGRESOS_GENERALES'},
                   {'id': 3, 'codigo': '2.2.9', 'nombre': 'C', 'tipo': 'EGRESO', 'grupo': 'EGRESOS_OPERATIVOS'}]
        r = cuentas_mensuales(cuentas, {1: Decimal('100'), 3: Decimal('30')}, Decimal('50'))
        self.assertEqual((r['total_ingresos'], r['total_egresos'], r['saldo']), (Decimal('100'), Decimal('30'), Decimal('120')))
        self.assertEqual([c['total'] for c in r['grupos'][0]['cuentas']], [Decimal('100'), Decimal('0')])  # incluye las de 0


class ContabilidadApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        plan.crear_plan(apps, None)
        catalogo()
        cuentas_tipo.asignar(apps, None)
        p = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        cls.capilla = CapillaModel.objects.create(nombre='C1', parroquia=p)
        cls.otra = CapillaModel.objects.create(nombre='C2', parroquia=p)
        cls.admin = usuario('admin', 'ADMINISTRADOR')
        cls.parroco = usuario('parroco', 'PARROCO', cls.capilla)
        cls.secretario = usuario('secretario', 'SECRETARIO', cls.capilla)
        cls.sacerdote = usuario('sacerdote', 'SACERDOTE', cls.capilla)
        cls.feligres = usuario('feligres', 'FELIGRES')
        cls.dia = dia_libre()
        cls.ingreso = CuentaContableModel.objects.get(codigo='1.1.5')
        cls.egreso = CuentaContableModel.objects.get(codigo='2.2.9')

    def mov(self, cuenta=None, monto='100', fecha=None, capilla=None):
        return self.client.post(MOV, {'capilla': str((capilla or self.capilla).id), 'cuenta': str((cuenta or self.ingreso).id),
                                      'fecha': (fecha or timezone.localdate()).isoformat(), 'monto': monto,
                                      'detalle': 'colecta domingo'}, format='json')

    def reserva(self, codigo='MISA_DIFUNTO'):
        inicio = timezone.make_aware(datetime.combine(self.dia, time(9)))
        r = self.client.post(RESERVAS, {'capilla': str(self.capilla.id), 'tipo_evento_capilla': oferta(self.capilla, codigo),
                                        'fecha_hora_inicio': inicio.isoformat(), 'solicitante_nombre': 'familia x'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        return r.data

    def pagar(self, reserva, monto, recibo='R1'):
        return self.client.post(f"{RESERVAS}{reserva['id']}/pagos/", {'monto': monto, 'metodo': 'QR', 'nro_recibo': recibo}, format='json')

    def test_permisos(self):
        self.assertEqual(self.client.get(MOV).status_code, status.HTTP_401_UNAUTHORIZED)
        for u in (self.sacerdote, self.feligres):
            self.client.force_authenticate(u)
            self.assertEqual(self.client.get(MOV).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.secretario)
        r = self.mov()
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual((r.data['tipo'], r.data['detalle'], r.data['origen']), ('INGRESO', 'COLECTA DOMINGO', 'MANUAL'))
        self.assertEqual(self.mov(capilla=self.otra).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(MOV, {'capilla': str(self.otra.id)}).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.delete(f"{MOV}{r.data['id']}/", {'motivo': 'x'}, format='json').status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post(f'{CIERRES}cerrar/', {}, format='json').status_code, status.HTTP_403_FORBIDDEN)
        # Anular: con motivo; nunca borrado físico
        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.client.delete(f"{MOV}{r.data['id']}/", {}, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        r = self.client.delete(f"{MOV}{r.data['id']}/", {'motivo': 'error'}, format='json')
        self.assertEqual((r.status_code, r.data['estado']), (status.HTTP_200_OK, 'ANULADO'))
        self.assertEqual(MovimientoContableModel.objects.count(), 1)
        # Validaciones
        self.assertEqual(self.mov(monto='0').status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.mov(fecha=timezone.localdate() + timedelta(days=1)).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.post(MOV, {}, format='json').status_code, status.HTTP_400_BAD_REQUEST)

    def test_ingreso_automatico_de_reservas(self):
        self.client.force_authenticate(self.secretario)
        res = self.reserva()  # MISA DE DIFUNTO -> 1.1.1
        total = Decimal(res['monto_total'])
        self.assertEqual(self.pagar(res, str(total / 2)).status_code, status.HTTP_201_CREATED)
        self.assertFalse(MovimientoContableModel.objects.exists())  # anticipo: todavía no es ingreso
        self.assertEqual(self.pagar(res, str(total / 2), 'R2').status_code, status.HTTP_201_CREATED)
        m = MovimientoContableModel.objects.get()
        self.assertEqual((m.monto, m.cuenta.codigo, m.origen, m.tipo, m.nro_comprobante, str(m.reserva_id)),
                         (total, '1.1.1', 'RESERVA', 'INGRESO', 'R1, R2', res['id']))
        # Idempotente
        NotificadorContableDjango().reserva_pagada(res['id'])
        self.assertEqual(MovimientoContableModel.objects.count(), 1)
        # No se anula a mano: se anula el pago
        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.client.delete(f'{MOV}{m.id}/', {'motivo': 'x'}, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        pago = self.client.get(f"{RESERVAS}{res['id']}/pagos/").data[0]
        self.assertEqual(self.client.post(f"/api/liturgia/pagos/{pago['id']}/anular/", {'motivo': 'recibo duplicado'},
                                          format='json').status_code, status.HTTP_200_OK)
        m.refresh_from_db()
        self.assertEqual((m.estado, m.motivo_anulacion), ('ANULADO', 'PAGO ANULADO: RECIBO DUPLICADO'))
        # Se vuelve a pagar: nuevo ingreso válido, el anulado queda como historial
        self.assertEqual(self.pagar(res, str(total / 2), 'R3').status_code, status.HTTP_201_CREATED)
        self.assertEqual(list(MovimientoContableModel.objects.order_by('created_at').values_list('estado', flat=True)),
                         ['ANULADO', 'VALIDO'])

    def test_tipo_sin_cuenta_va_a_donacion(self):
        TipoEventoModel.objects.filter(codigo='MISA_SALUD').update(cuenta_contable=None)
        self.client.force_authenticate(self.secretario)
        res = self.reserva('MISA_SALUD')
        self.assertEqual(self.pagar(res, res['monto_total']).status_code, status.HTTP_201_CREATED)
        self.assertEqual(MovimientoContableModel.objects.get().cuenta.codigo, '1.1.14')

    def test_mes_cerrado_bloquea_y_cuentas_mensuales(self):
        anterior = mes_anterior()
        hace_dos = (anterior - timedelta(days=1)).replace(day=1)
        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.mov(monto='500', fecha=hace_dos).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.mov(cuenta=self.egreso, monto='200', fecha=hace_dos).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.mov(monto='80', fecha=anterior).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.mov(cuenta=self.egreso, monto='30', fecha=anterior).status_code, status.HTTP_201_CREATED)
        datos = {'capilla': str(self.capilla.id), 'anio': anterior.year, 'mes': anterior.month}
        r = self.client.post(f'{CIERRES}cerrar/', datos, format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)
        self.assertEqual([r.data[k] for k in ('saldo_anterior', 'total_ingresos', 'total_egresos', 'saldo_final')],
                         ['300.00', '80.00', '30.00', '350.00'])
        self.assertEqual(self.client.post(f'{CIERRES}cerrar/', datos, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        # Mes cerrado: ni movimientos nuevos ni anulaciones
        self.assertEqual(self.mov(fecha=anterior).status_code, status.HTTP_400_BAD_REQUEST)
        mid = MovimientoContableModel.objects.filter(fecha=anterior).first().id
        self.assertEqual(self.client.delete(f'{MOV}{mid}/', {'motivo': 'x'}, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        # Informe de cuentas mensuales (formato del libro)
        r = self.client.get('/api/contabilidad/informes/mensual/', {'capilla': str(self.capilla.id), 'anio': anterior.year, 'mes': anterior.month})
        self.assertEqual((r.data['saldo_anterior'], r.data['total_ingresos'], r.data['total_egresos'], r.data['saldo']),
                         (Decimal('300'), Decimal('80'), Decimal('30'), Decimal('350')))
        self.assertEqual(r.data['cierre']['estado'], 'CERRADO')
        self.assertEqual([g['grupo'] for g in r.data['grupos']], ['INGRESOS_GENERALES', 'EGRESOS_ADMINISTRATIVOS', 'EGRESOS_OPERATIVOS'])
        self.assertEqual(len(r.data['grupos'][0]['cuentas']), 15)
        anual = self.client.get('/api/contabilidad/informes/anual/', {'capilla': str(self.capilla.id), 'anio': anterior.year}).data
        self.assertEqual(anual['meses'][anterior.month - 1]['ingresos'], Decimal('80'))
        # Reabrir: solo administración
        self.assertEqual(self.client.post(f'{CIERRES}reabrir/', datos, format='json').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(f'{CIERRES}reabrir/', datos, format='json').data['estado'], 'REABIERTO')
        self.assertEqual(self.mov(fecha=anterior).status_code, status.HTTP_201_CREATED)

    def test_cuentas_baja_logica(self):
        self.client.force_authenticate(self.secretario)
        self.assertEqual(len(self.client.get('/api/contabilidad/cuentas/').data), 34)
        self.assertEqual(self.client.delete(f'/api/contabilidad/cuentas/{self.egreso.id}/').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.delete(f'/api/contabilidad/cuentas/{self.egreso.id}/').data['estado'], 'INACTIVA')
        self.assertEqual(self.mov(cuenta=self.egreso).status_code, status.HTTP_400_BAD_REQUEST)
        r = self.client.post('/api/contabilidad/cuentas/', {'codigo': '1.1.1', 'nombre': 'x', 'tipo': 'INGRESO', 'grupo': 'INGRESOS_GENERALES'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)  # código duplicado

    def test_comando_ingresos_de_reservas_pagadas_sin_ingreso(self):
        self.client.force_authenticate(self.secretario)
        res = self.reserva()
        self.assertEqual(self.pagar(res, res['monto_total']).status_code, status.HTTP_201_CREATED)
        # Simula una reserva pagada antes de existir la contabilidad (sin ingreso válido)
        MovimientoContableModel.objects.update(estado='ANULADO')
        out = StringIO()
        call_command('registrar_ingresos_reservas', '--simular', stdout=out)
        self.assertIn('1', out.getvalue())
        self.assertEqual(MovimientoContableModel.objects.filter(estado='VALIDO').count(), 0)
        call_command('registrar_ingresos_reservas', stdout=StringIO())
        m = MovimientoContableModel.objects.get(estado='VALIDO')
        self.assertEqual((m.origen, m.cuenta.codigo, m.monto, str(m.reserva_id)), ('RESERVA', '1.1.1', Decimal(res['monto_total']), res['id']))
        call_command('registrar_ingresos_reservas', stdout=StringIO())  # idempotente
        self.assertEqual(MovimientoContableModel.objects.filter(estado='VALIDO').count(), 1)

    def test_exportar_excel_formato_libro_diario(self):
        from io import BytesIO
        from openpyxl import load_workbook
        anterior = mes_anterior()
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.client.get('/api/contabilidad/informes/excel/', {'anio': anterior.year}).status_code,
                         status.HTTP_400_BAD_REQUEST)  # sin capilla
        self.assertEqual(self.client.get('/api/contabilidad/informes/excel/', {'capilla': str(self.otra.id)}).status_code,
                         status.HTTP_403_FORBIDDEN)
        self.mov(monto='500', fecha=anterior)
        self.mov(cuenta=self.egreso, monto='120.50', fecha=anterior)
        r = self.client.get('/api/contabilidad/informes/excel/', {'capilla': str(self.capilla.id), 'anio': anterior.year})
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        wb = load_workbook(BytesIO(r.content))
        self.assertEqual(wb.sheetnames[0], f'ENERO {anterior.year}')
        self.assertEqual(len(wb.sheetnames), 12)
        from apps.contabilidad.adapters.primary.excel import MESES
        ws = wb[f'{MESES[anterior.month - 1]} {anterior.year}']
        self.assertEqual(ws['A1'].value, f'LIBRO DIARIO "{MESES[anterior.month - 1]}" {anterior.year}')
        self.assertEqual([ws[f'{c}3'].value for c in 'ABCDEF'], ['FECHA', 'DETALLE', 'GLOSA', 'N° REC/FAC', 'INGRESO', 'GASTOS'])
        self.assertEqual((ws['E4'].value, ws['F5'].value), (500, 120.5))
        self.assertIn('A1:F2', [str(m) for m in ws.merged_cells.ranges])
        # Mismas posiciones que el libro del Santuario con el plan de cuentas inicial
        self.assertEqual((ws['I6'].value, ws['J21'].value, ws['J22'].value, ws['J46'].value, ws['I50'].value),
                         ('1.1.1', 'SALDO MES ANTERIOR', 'TOTAL INGRESOS', 'TOTAL EGRESOS', 'SALDO'))
        self.assertEqual((ws['K10'].value, ws['K22'].value, ws['K45'].value, ws['K46'].value, ws['K49'].value, ws['K50'].value),
                         (500, 500, 120.5, 120.5, -120.5, 379.5))
        r = self.client.get('/api/contabilidad/informes/excel/', {'capilla': str(self.capilla.id), 'anio': anterior.year, 'mes': anterior.month})
        self.assertEqual(len(load_workbook(BytesIO(r.content)).sheetnames), 1)
