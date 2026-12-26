"""
Precios de certificados por capilla, Nº de recibo al imprimir, ingreso automático en contabilidad y
registro de la impresión en la auditoría. Solo base temporal de tests.
"""
from datetime import date
from decimal import Decimal
from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.contabilidad.models import CierreMensualModel, CuentaContableModel, MovimientoContableModel
from apps.sacramentos.models import (
    AuditoriaPartidaModel, CapillaModel, ImpresionCertificadoModel, LibroSacramentalModel, ParroquiaModel,
    PrecioCertificadoModel,
)

User = get_user_model()
PRECIOS = '/api/sacramentos/precios-certificado/'


def usuario(nombre, rol, capillas=()):
    u = User.objects.create_user(username=nombre, password='x-no-usada')
    u.groups.add(Group.objects.get_or_create(name=rol)[0])
    u.capillas.set(capillas)
    return u


class PreciosCertificadoTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia = ParroquiaModel.objects.create(nombre='PARROQUIA PRUEBA')
        cls.capilla = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA A')
        cls.otra = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA B')
        cls.parroco = usuario('parroco', 'PARROCO', [cls.capilla])
        cls.secretario = usuario('secretario', 'SECRETARIO', [cls.capilla])
        cls.cuenta = CuentaContableModel.objects.get(codigo='1.1.11')

    def test_migracion_certificados_a_70_en_sede_y_santuario(self):
        p = self.capilla.parroquia
        sede = CapillaModel.objects.create(parroquia=p, nombre='SANTÍSIMA TRINIDAD', es_sede_principal=True)
        santuario = CapillaModel.objects.create(parroquia=p, nombre='SANTUARIO "JESÚS DEL GRAN PODER"')
        PrecioCertificadoModel.objects.create(capilla=santuario, tipo_sacramento='MATRIMONIO', precio=100, cuenta_contable=self.cuenta)
        PrecioCertificadoModel.objects.create(capilla=self.otra, tipo_sacramento='BAUTISMO', precio=50)
        import_module('apps.sacramentos.migrations.0017_certificados_a_70_bs').aplicar(apps, None)
        for c in (sede, santuario):
            self.assertEqual(list(c.precios_certificado.values_list('precio', 'estado')), [(Decimal('70'), 'ACTIVO')] * 4)
        self.assertEqual(santuario.precios_certificado.get(tipo_sacramento='MATRIMONIO').cuenta_contable, self.cuenta)
        self.assertEqual(self.otra.precios_certificado.get().precio, Decimal('50'))

    def test_parroco_registra_y_edita_precio_en_su_capilla(self):
        self.client.force_authenticate(self.parroco)
        r = self.client.post(PRECIOS, {'capilla': str(self.capilla.id), 'tipo_sacramento': 'BAUTISMO', 'precio': '90',
                                       'cuenta_contable': str(self.cuenta.id)}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['cuenta_codigo'], '1.1.11')
        dup = self.client.post(PRECIOS, {'capilla': str(self.capilla.id), 'tipo_sacramento': 'BAUTISMO', 'precio': '5'},
                               format='json')
        self.assertEqual(dup.status_code, 400)
        self.assertIn('tipo_sacramento', dup.data)
        self.assertEqual(self.client.patch(f"{PRECIOS}{r.data['id']}/", {'precio': '95.50'}, format='json').status_code, 200)
        self.assertEqual(PrecioCertificadoModel.objects.get().precio, Decimal('95.50'))
        # Dar de baja = INACTIVO, sin borrado físico
        self.assertEqual(self.client.delete(f"{PRECIOS}{r.data['id']}/").status_code, 204)
        self.assertEqual(PrecioCertificadoModel.objects.get().estado, 'INACTIVO')

    def test_jurisdiccion_roles_y_validaciones(self):
        self.client.force_authenticate(self.parroco)
        fuera = self.client.post(PRECIOS, {'capilla': str(self.otra.id), 'tipo_sacramento': 'BAUTISMO', 'precio': '9'},
                                 format='json')
        self.assertEqual(fuera.status_code, 403)
        sin_cuenta = self.client.post(PRECIOS, {'capilla': str(self.capilla.id), 'tipo_sacramento': 'BAUTISMO',
                                                'precio': '90'}, format='json')
        self.assertEqual(sin_cuenta.data['cuenta_codigo'], '1.1.11')  # cuenta del certificado por defecto
        negativo = self.client.post(PRECIOS, {'capilla': str(self.capilla.id), 'tipo_sacramento': 'MATRIMONIO',
                                              'precio': '-1'}, format='json')
        self.assertEqual(negativo.status_code, 400)
        egreso = CuentaContableModel.objects.filter(tipo='EGRESO').first()
        r = self.client.post(PRECIOS, {'capilla': str(self.capilla.id), 'tipo_sacramento': 'MATRIMONIO', 'precio': '1',
                                       'cuenta_contable': str(egreso.id)}, format='json')
        self.assertEqual(r.status_code, 400)
        PrecioCertificadoModel.objects.create(capilla=self.otra, tipo_sacramento='BAUTISMO', precio=50)
        self.assertEqual([p['capilla_nombre'] for p in self.client.get(PRECIOS).data], ['CAPILLA A'])  # no ve la otra
        # El secretario solo lee
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.client.get(PRECIOS).status_code, 200)
        r = self.client.post(PRECIOS, {'capilla': str(self.capilla.id), 'tipo_sacramento': 'BAUTISMO', 'precio': '9'},
                             format='json')
        self.assertEqual(r.status_code, 403)


class ImpresionConIngresoTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia = ParroquiaModel.objects.create(nombre='PARROQUIA PRUEBA')
        cls.capilla = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA A')
        cls.libro = LibroSacramentalModel.objects.create(
            capilla=cls.capilla, tipo_sacramento='MATRIMONIO', numero_libro='3', fecha_apertura=date(2020, 1, 1))
        cls.secretario = usuario('secretario', 'SECRETARIO', [cls.capilla])

    def crear_matrimonio(self):
        self.client.force_authenticate(self.secretario)
        r = self.client.post('/api/sacramentos/matrimonios/', {
            'libro': str(self.libro.id), 'numero_folio': '7', 'numero_partida': '12', 'fecha_sacramento': '2024-01-01',
            'novio': {'nombres': 'JUAN', 'apellido_paterno': 'PEREZ', 'sexo': 'M', 'fecha_nacimiento': '1990-01-01'},
            'novia': {'nombres': 'ANA', 'apellido_paterno': 'QUISPE', 'sexo': 'F', 'fecha_nacimiento': '1992-01-01'},
        }, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        return r.data['partida']

    def precio(self, monto='100'):
        return PrecioCertificadoModel.objects.create(
            capilla=self.capilla, tipo_sacramento='MATRIMONIO', precio=monto,
            cuenta_contable=CuentaContableModel.objects.get(codigo='1.1.12'))

    def test_imprimir_registra_ingreso_y_auditoria(self):
        partida = self.crear_matrimonio()
        self.precio()
        base = f'/api/sacramentos/matrimonios/{partida}/'
        info = self.client.get(f'{base}precio-certificado/').data
        self.assertEqual((info['configurado'], info['precio']), (True, '100.00'))
        # Con precio, el recibo es obligatorio
        r = self.client.post(f'{base}impresiones/', {'numero_papel': '5001'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('numero_recibo', r.data)
        r = self.client.post(f'{base}impresiones/', {'numero_papel': '5001', 'numero_recibo': ' r-77 '}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data['numero_recibo'], r.data['monto']), ('R-77', '100.00'))
        m = MovimientoContableModel.objects.get()
        self.assertEqual((m.tipo, m.origen, m.monto, m.nro_comprobante), ('INGRESO', 'CERTIFICADO', Decimal('100.00'), 'R-77'))
        self.assertEqual(m.cuenta.codigo, '1.1.12')
        self.assertEqual(m.capilla_id, self.capilla.id)
        self.assertEqual(m.detalle, 'CERTIFICADO DE MATRIMONIO · JUAN PEREZ Y ANA QUISPE')
        self.assertIn('HOJA Nº 5001', m.glosa)
        self.assertEqual(m.impresion_certificado_id, ImpresionCertificadoModel.objects.get().id)
        audit = AuditoriaPartidaModel.objects.get(accion='IMPRESION')
        self.assertIn('RECIBO Nº R-77', audit.motivo_justificacion)
        self.assertEqual(audit.datos_nuevos['numero_papel'], '5001')
        # La auditoría la muestra
        self.client.force_authenticate(usuario('parroco', 'PARROCO', [self.capilla]))
        logs = self.client.get('/api/sacramentos/auditorias/?accion=IMPRESION').data['results']
        self.assertEqual(len(logs), 1)

    def test_sin_precio_no_imprime(self):
        partida = self.crear_matrimonio()
        r = self.client.post(f'/api/sacramentos/matrimonios/{partida}/impresiones/',
                             {'numero_papel': '1', 'numero_recibo': '1'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('Precios de Certificados', r.data['detail'])
        self.assertFalse(ImpresionCertificadoModel.objects.exists())

    def test_gratuito_sin_ingreso_y_mes_cerrado_no_deja_rastro(self):
        partida = self.crear_matrimonio()
        p = self.precio('0')
        url = f'/api/sacramentos/matrimonios/{partida}/impresiones/'
        self.assertEqual(self.client.post(url, {'numero_papel': '1'}, format='json').status_code, 201)
        self.assertFalse(MovimientoContableModel.objects.exists())
        # Mes cerrado: no se imprime ni queda impresión, ingreso o auditoría a medias
        p.precio = 100
        p.save()
        hoy = timezone.localdate()
        CierreMensualModel.objects.create(capilla=self.capilla, anio=hoy.year, mes=hoy.month, total_ingresos=0,
                                          total_egresos=0, saldo_anterior=0, saldo_final=0, fecha=timezone.now())
        r = self.client.post(url, {'numero_papel': '2', 'numero_recibo': '9'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('cerrado', r.data['detail'])
        self.assertEqual(ImpresionCertificadoModel.objects.count(), 1)
        self.assertEqual(AuditoriaPartidaModel.objects.filter(accion='IMPRESION').count(), 1)
