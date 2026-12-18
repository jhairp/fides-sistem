"""Calendario público (sin sesión), registro de feligreses y reservas web/WhatsApp. Base temporal de tests."""
from datetime import datetime, time, timedelta
from unittest import TestCase as UnitTestCase

from django.core.cache import cache
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.authentication.models import User
from apps.liturgia.domain.publico import faltantes_calendario
from apps.liturgia.models import HorarioAtencionModel, ReservaEventoModel
from apps.liturgia.tests.test_horarios import dia_libre, usuario
from apps.liturgia.tests.utils import catalogo, oferta
from apps.sacramentos.models import CapillaModel, ParroquiaModel

PUBLICO = '/api/liturgia/publico/capillas/'
RESERVAS = '/api/liturgia/reservas/'


class CriterioTests(UnitTestCase):
    def test_capilla_completa(self):
        completa = {'estado': 'ACTIVA', 'whatsapp': '59171234567', 'telefono': '2222222', 'direccion': 'AV. X',
                    'coordenadas_gps': '', 'clero': 1}
        self.assertEqual(faltantes_calendario(completa), [])
        self.assertEqual(faltantes_calendario({**completa, 'whatsapp': ' ', 'clero': 0}),
                         ['WHATSAPP', 'UN PÁRROCO, RECTOR O SACERDOTE ASIGNADO'])
        self.assertEqual(faltantes_calendario({**completa, 'direccion': '', 'coordenadas_gps': '-16.5,-68.1'}), [])
        self.assertTrue(faltantes_calendario({**completa, 'legacy_source': 'ACCESS'}))


class CalendarioPublicoTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        p = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        datos = dict(parroquia=p, whatsapp='59171234567', telefono='2222222', direccion='AV. SIEMPRE VIVA')
        cls.completa = CapillaModel.objects.create(nombre='COMPLETA', **datos)
        cls.sin_whatsapp = CapillaModel.objects.create(nombre='SIN WHATSAPP', **{**datos, 'whatsapp': None})
        cls.sin_clero = CapillaModel.objects.create(nombre='SIN CLERO', **datos)
        catalogo()
        usuario('cura', 'SACERDOTE', cls.completa)
        usuario('cura2', 'SACERDOTE', cls.sin_whatsapp)
        usuario('secre', 'SECRETARIO', cls.sin_clero)  # un secretario no basta
        cls.staff = usuario('secretario', 'SECRETARIO', cls.completa)
        cls.dia = dia_libre()
        for c in (cls.completa, cls.sin_clero):
            HorarioAtencionModel.objects.create(capilla=c, dia_semana=cls.dia.weekday(), hora_inicio=time(8), hora_fin=time(18))

    def setUp(self):
        cache.clear()  # límites de frecuencia por IP

    def en(self, h):
        return timezone.make_aware(datetime.combine(self.dia, time(h)))

    def solicitud(self, capilla=None, codigo='MISA_FIESTA', h=10, **extra):
        return self.client.post(RESERVAS, {'capilla': str((capilla or self.completa).id),
                                           'tipo_evento_capilla': oferta(capilla or self.completa, codigo),
                                           'fecha_hora_inicio': self.en(h).isoformat(), 'solicitante_nombre': 'familia x',
                                           'intencion': 'por la salud de x', **extra}, format='json')

    def test_anonimo_solo_lectura_y_capillas_incompletas_ocultas(self):
        r = self.client.get(PUBLICO)
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual([c['nombre'] for c in r.data], ['COMPLETA'])
        self.assertTrue(any(o['tipo_codigo'] == 'MISA_DIFUNTO' for o in r.data[0]['ofertas']))
        semana = self.client.get(f'{PUBLICO}{self.completa.id}/semana/', {'desde': self.dia.isoformat(), 'hasta': self.dia.isoformat()})
        self.assertEqual(semana.status_code, status.HTTP_200_OK)
        self.assertTrue(semana.data['libres'])
        self.assertEqual(self.client.get(f'{PUBLICO}{self.sin_clero.id}/semana/').status_code, status.HTTP_404_NOT_FOUND)

    def test_rango_de_un_mes_hasta_42_dias(self):
        desde = self.dia - timedelta(days=10)
        r = self.client.get(f'{PUBLICO}{self.completa.id}/semana/', {'desde': desde.isoformat(), 'hasta': (desde + timedelta(days=41)).isoformat()})
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data['hasta'], (desde + timedelta(days=41)).isoformat())
        self.assertTrue(r.data['libres'])
        # Más de 42 días se recorta; hasta antes de desde es 400
        r = self.client.get(f'{PUBLICO}{self.completa.id}/semana/', {'desde': desde.isoformat(), 'hasta': (desde + timedelta(days=90)).isoformat()})
        self.assertEqual(r.data['hasta'], (desde + timedelta(days=41)).isoformat())
        r = self.client.get(f'{PUBLICO}{self.completa.id}/semana/', {'desde': desde.isoformat(), 'hasta': (desde - timedelta(days=1)).isoformat()})
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        # Solo lectura; escribir sigue exigiendo sesión
        self.assertEqual(self.client.post(PUBLICO, {}).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.solicitud().status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get('/api/liturgia/disponibilidad/').status_code, status.HTTP_401_UNAUTHORIZED)

    def test_privacidad_de_eventos_ajenos(self):
        self.client.force_authenticate(self.staff)
        r = self.solicitud(codigo='MISA_DIFUNTO', h=9)
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual(self.client.post(f"{RESERVAS}{r.data['id']}/pagos/", {'monto': '10', 'metodo': 'QR'}, format='json').status_code,
                         status.HTTP_201_CREATED)
        self.client.force_authenticate(None)
        semana = self.client.get(f'{PUBLICO}{self.completa.id}/semana/', {'desde': self.dia.isoformat()}).data
        evento = semana['eventos'][0]
        self.assertEqual((evento['tipo_codigo'], evento['estado_pago']), ('MISA_DIFUNTO', 'PAGO_PARCIAL'))
        self.assertFalse({'monto_total', 'saldo', 'pagado', 'solicitante_nombre', 'intencion', 'titulo', 'reservas'} & set(evento))
        for privado in ('FAMILIA X', 'POR LA SALUD'):
            self.assertNotIn(privado, str(semana))

    def test_registro_y_reserva_del_feligres(self):
        datos = {'username': 'maria', 'password': 'Clave-segura-2026', 'nombres': 'maria', 'apellido_paterno': 'quispe'}
        self.assertEqual(self.client.post('/api/auth/registro/', {**datos, 'password': '123'}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)
        r = self.client.post('/api/auth/registro/', datos, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual((r.data['role'], r.data['capillas'], r.data['persona']['nombres']), ('FELIGRES', [], 'MARIA'))
        self.assertEqual(self.client.post('/api/auth/registro/', datos, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        maria = User.objects.get(username='maria')
        self.client.force_authenticate(maria)
        # Solicitud web y por WhatsApp: quedan SOLICITADA, a su nombre
        r = self.solicitud()
        self.assertEqual((r.status_code, r.data['estado'], r.data['origen']), (status.HTTP_201_CREATED, 'SOLICITADA', 'WEB'))
        r2 = self.solicitud(h=14, origen='WHATSAPP')
        self.assertEqual(r2.data['origen'], 'WHATSAPP')
        self.assertEqual(ReservaEventoModel.objects.filter(usuario=maria).count(), 2)
        # Capilla incompleta: no recibe reservas en línea
        self.assertEqual(self.solicitud(capilla=self.sin_clero).status_code, status.HTTP_400_BAD_REQUEST)
        # Mis reservas: solo las suyas; cancela las suyas sin pago
        self.assertEqual(len(self.client.get(RESERVAS).data), 2)
        self.assertEqual(self.client.delete(f"{RESERVAS}{r.data['id']}/").data['estado'], 'CANCELADA')
        otro = usuario('otro', 'FELIGRES')
        self.client.force_authenticate(otro)
        self.assertEqual(self.client.get(RESERVAS).data, [])
        self.assertEqual(self.client.delete(f"{RESERVAS}{r2.data['id']}/").status_code, status.HTTP_404_NOT_FOUND)
