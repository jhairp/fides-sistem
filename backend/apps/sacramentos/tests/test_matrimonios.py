"""Pruebas de escritura de matrimonios (Fase 1.1). Usan solo la base temporal de tests."""
from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from apps.sacramentos.models import (
    AuditoriaPartidaModel,
    CapillaModel,
    LibroSacramentalModel,
    ParroquiaModel,
    PartidaBaseModel,
)

URL = '/api/sacramentos/matrimonios/'
User = get_user_model()


class MatrimonioEscrituraTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia = ParroquiaModel.objects.create(nombre='PARROQUIA PRUEBA')
        cls.capilla_a = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA A')
        cls.capilla_b = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA B')
        cls.libro_a = LibroSacramentalModel.objects.create(
            capilla=cls.capilla_a, tipo_sacramento='MATRIMONIO', numero_libro='1', fecha_apertura=date(2020, 1, 1))
        cls.libro_b = LibroSacramentalModel.objects.create(
            capilla=cls.capilla_b, tipo_sacramento='MATRIMONIO', numero_libro='1', fecha_apertura=date(2020, 1, 1))
        cls.libro_bautismo = LibroSacramentalModel.objects.create(
            capilla=cls.capilla_a, tipo_sacramento='BAUTISMO', numero_libro='2', fecha_apertura=date(2020, 1, 1))

        def usuario(nombre, rol, capillas=()):
            u = User.objects.create_user(username=nombre, password='x-no-usada')
            u.groups.add(Group.objects.get_or_create(name=rol)[0])
            u.capillas.set(capillas)
            return u

        cls.secretario = usuario('secretario', 'SECRETARIO', [cls.capilla_a])
        cls.parroco = usuario('parroco', 'PARROCO', [cls.capilla_a])
        cls.feligres = usuario('feligres', 'FELIGRES')

    def payload(self, libro=None, folio='3', partida='7'):
        contrayente = {'apellido_paterno': 'PRUEBA', 'ci': f'1-{folio}-{partida}', 'fecha_nacimiento': '1990-01-01'}
        return {
            'libro': str((libro or self.libro_a).id),
            'numero_folio': folio,
            'numero_partida': partida,
            'fecha_sacramento': '2024-06-01',
            'novio': {**contrayente, 'nombres': 'NOVIO'},
            'novia': {**contrayente, 'nombres': 'NOVIA', 'ci': f'2-{folio}-{partida}'},
            'testigo_1': {'nombres': 'TESTIGO UNO'},
            'reg_civil_oficialia': '10',
            'reg_civil_fecha': '2024-05-01',
            'motivo_edicion': {'tipo': 'CORRECCION_ARZOBISPADO', 'detalle': 'PRUEBA'},
        }

    def crear(self, **kw):
        self.client.force_authenticate(self.secretario)
        return self.client.post(URL, self.payload(**kw), format='json')

    def test_anonimo_401_y_feligres_403(self):
        self.assertEqual(self.client.post(URL, self.payload(), format='json').status_code,
                         status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.feligres)
        self.assertEqual(self.client.post(URL, self.payload(), format='json').status_code,
                         status.HTTP_403_FORBIDDEN)

    def test_secretario_crea_con_auditoria(self):
        r = self.crear()
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        partida = PartidaBaseModel.objects.get(pk=r.data['partida'])
        m = partida.matrimonio
        self.assertEqual((m.novio.sexo, m.novia.sexo), ('M', 'F'))
        self.assertEqual(m.testigo_1.nombres, 'TESTIGO UNO')
        self.assertEqual(m.reg_civil_fecha, date(2024, 5, 1))
        audit = AuditoriaPartidaModel.objects.get(partida=partida)
        self.assertEqual(audit.accion, 'CREACION')
        self.assertEqual(audit.datos_nuevos['reg_civil_fecha'], '2024-05-01')

    def test_validaciones_400(self):
        self.client.force_authenticate(self.secretario)
        datos = self.payload()
        del datos['novia']['fecha_nacimiento']  # el CI es opcional; la fecha de nacimiento no
        self.assertEqual(self.client.post(URL, datos, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        # libro de otro sacramento
        r = self.crear(libro=self.libro_bautismo)
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        # ubicación duplicada
        self.crear()
        r = self.crear()
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(PartidaBaseModel.objects.count(), 1)

    def test_jurisdiccion(self):
        self.assertEqual(self.crear(libro=self.libro_b).status_code, status.HTTP_403_FORBIDDEN)
        self.crear()
        r = self.client.get(URL)
        self.assertEqual(r.data['count'], 1)

    def test_editar_anular_y_405(self):
        partida_id = self.crear().data['partida']
        r = self.client.put(f'{URL}{partida_id}/', self.payload(folio='4'), format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)
        self.assertTrue(AuditoriaPartidaModel.objects.filter(partida_id=partida_id, accion='MODIFICACION').exists())

        self.assertEqual(self.client.post(f'{URL}{partida_id}/anular/', {'motivo': 'X'}, format='json').status_code,
                         status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.parroco)
        r = self.client.post(f'{URL}{partida_id}/anular/', {'motivo': 'DUPLICADA'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.delete(f'{URL}{partida_id}/').status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_certificado_pdf(self):
        partida_id = self.crear().data['partida']
        r = self.client.get(f'{URL}{partida_id}/certificado/')
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertTrue(r.content.startswith(b'%PDF'))
