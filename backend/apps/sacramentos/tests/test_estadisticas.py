from datetime import date
from decimal import Decimal

from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.authentication.models import User
from apps.contabilidad.models import CuentaContableModel, MovimientoContableModel
from apps.sacramentos.models import CapillaModel, LibroSacramentalModel, ParroquiaModel, PartidaBaseModel

URL = '/api/sacramentos/estadisticas/'


class EstadisticasDashboardTests(APITestCase):
    def setUp(self):
        self.anio = timezone.localdate().year
        parroquia = ParroquiaModel.objects.create(nombre='P')
        self.propia = CapillaModel.objects.create(nombre='A', parroquia=parroquia)
        self.ajena = CapillaModel.objects.create(nombre='B', parroquia=parroquia)
        self.admin = User.objects.create_superuser('jefe', password='x')
        self.sacerdote = self._usuario('sac', 'SACERDOTE')
        self.secretario = self._usuario('sec', 'SECRETARIO')
        self.rector = self._usuario('rec', 'RECTOR')
        self.n = 0

    def _usuario(self, nombre, rol):
        u = User.objects.create_user(nombre, password='x')
        u.groups.add(Group.objects.get_or_create(name=rol)[0])
        u.capillas.add(self.propia)
        return u

    def _partida(self, fecha, capilla=None, tipo='BAUTISMO', **extra):
        self.n += 1
        libro, _ = LibroSacramentalModel.objects.get_or_create(
            capilla=capilla or self.propia, tipo_sacramento=tipo, numero_libro='1',
            defaults={'fecha_apertura': date(2000, 1, 1)})
        return PartidaBaseModel.objects.create(libro=libro, numero_folio='1', numero_partida=str(self.n),
                                               fecha_sacramento=fecha, registrado_por=self.admin, **extra)

    def _movimiento(self, codigo, monto, fecha, capilla=None, **extra):
        cuenta = CuentaContableModel.objects.get(codigo=codigo)
        MovimientoContableModel.objects.create(capilla=capilla or self.propia, cuenta=cuenta, tipo=cuenta.tipo,
                                               fecha=fecha, monto=Decimal(monto), origen='MANUAL', **extra)

    def _get(self, usuario, **params):
        self.client.force_authenticate(usuario)
        return self.client.get(URL, params)

    def test_anonimo_y_delete(self):
        self.assertEqual(self.client.get(URL).status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.delete(URL).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_fecha_imposible_se_cuenta_aparte(self):
        self._partida(date(2020, 3, 1))
        self._partida(date(2800, 12, 28))
        self._partida(date(1753, 1, 31))
        d = self._get(self.admin, anio=2020).data
        self.assertEqual(d['por_anio'], [{'anio': 2020, 'BAUTISMO': 1}])
        self.assertEqual(d['por_mes'][2]['BAUTISMO'], 1)
        self.assertEqual(d['revisar']['fecha_imposible'], 2)
        self.assertEqual(d['totales']['bautismos'], 3)
        self.assertNotIn(2800, d['anios'])

    def test_anuladas_e_importadas(self):
        self._partida(date(2020, 3, 1), estado_partida='ANULADA')
        self._partida(date(2020, 3, 1), legacy_source='st', legacy_ref='1')
        self._partida(date(2020, 3, 1))
        d = self._get(self.admin, anio=2020).data
        self.assertEqual(d['por_mes'][2]['BAUTISMO'], 2)
        self.assertEqual(d['totales']['anuladas'], 1)
        self.assertEqual(d['totales']['registradas_mes'], 2)  # la importada no cuenta
        self.assertEqual(d['revisar']['sin_celebrante'], 2)

    def test_compara_con_el_anio_anterior(self):
        self._partida(date(2019, 12, 31))
        self._partida(date(2018, 12, 31))
        self.assertEqual(self._get(self.admin, anio=2020).data['anterior']['BAUTISMO'], 1)
        # El año en curso se compara solo hasta el mismo día
        self.assertEqual(self._get(self.admin).data['comparado_hasta'].year, self.anio - 1)

    def test_finanzas_validas_por_grupo(self):
        self._movimiento('1.1.1', '100', date(2020, 5, 2))
        self._movimiento('1.1.11', '30', date(2020, 5, 3))
        self._movimiento('1.1.1', '999', date(2020, 5, 3), estado='ANULADO')
        self._movimiento('2.1.1', '40', date(2020, 6, 1))
        self._movimiento('1.1.1', '500', date(2020, 5, 2), capilla=self.ajena)
        f = self._get(self.secretario, anio=2020).data['finanzas']
        self.assertEqual((f['ingresos'], f['egresos']), (130, 40))
        self.assertEqual(f['meses'][4], {'mes': 5, 'ingresos': 130, 'egresos': 0})
        self.assertEqual(f['ingresos_por_grupo'], {'MISAS': 100, 'SACRAMENTOS': 0, 'CERTIFICADOS': 30, 'OTROS': 0})

    def test_sacerdote_sin_dashboard_y_rector_ve_las_cifras_de_su_capilla(self):
        self._movimiento('1.1.1', '100', date(2015, 5, 2))
        self.assertEqual(self._get(self.sacerdote).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self._get(self.rector, anio=2015).data['finanzas']['ingresos'], 100)

    def test_capilla_y_anio(self):
        self._partida(date(2020, 3, 1))
        self._partida(date(2020, 3, 1), capilla=self.ajena)
        self.assertEqual(self._get(self.admin).data['totales']['bautismos'], 2)
        self.assertEqual(self._get(self.admin, capilla=str(self.ajena.id)).data['totales']['bautismos'], 1)
        d = self._get(self.rector).data
        self.assertEqual(d['totales']['bautismos'], 1)
        self.assertEqual([c['id'] for c in d['capillas']], [self.propia.id])
        self.assertEqual(self._get(self.rector, capilla=str(self.ajena.id)).status_code, status.HTTP_403_FORBIDDEN)
        for malo in ({'capilla': 'x'}, {'anio': 'x'}, {'anio': self.anio + 1}, {'anio': 1800}):
            self.assertEqual(self._get(self.admin, **malo).status_code, status.HTTP_400_BAD_REQUEST, malo)
