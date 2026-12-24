"""Pruebas de notas marginales (Fase 1.2). Usan solo la base temporal de tests."""
from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from apps.sacramentos.models import (
    AuditoriaPartidaModel,
    CapillaModel,
    LibroSacramentalModel,
    NotaMarginalModel,
    ParroquiaModel,
    PartidaBaseModel,
    PartidaBautismoModel,
    PersonaModel,
)

URL = '/api/sacramentos/notas-marginales/'
User = get_user_model()


class NotaMarginalTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia = ParroquiaModel.objects.create(nombre='PARROQUIA PRUEBA')
        cls.capilla_a = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA A')
        capilla_b = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA B')
        cls.secretario = User.objects.create_user(username='secretario', password='x-no-usada')
        cls.sacerdote = PersonaModel.objects.create(nombres='P. PRUEBA', apellido_paterno='X', tipo_persona='SACERDOTE')
        cls.sacerdote.parroquias_sacerdote.create(parroquia=parroquia, vinculo='PROPIO')

        def bautismo(capilla, numero):
            libro = LibroSacramentalModel.objects.create(
                capilla=capilla, tipo_sacramento='BAUTISMO', numero_libro=numero, fecha_apertura=date(2020, 1, 1))
            partida = PartidaBaseModel.objects.create(
                libro=libro, numero_folio='1', numero_partida='1', fecha_sacramento=date(2000, 1, 1), registrado_por=cls.secretario)
            persona = PersonaModel.objects.create(nombres='BAUTIZADO', apellido_paterno=numero)
            return PartidaBautismoModel.objects.create(partida=partida, bautizado=persona)

        cls.bautismo_a = bautismo(cls.capilla_a, '1')
        cls.bautismo_b = bautismo(capilla_b, '2')
        cls.libro_matrimonio = LibroSacramentalModel.objects.create(
            capilla=cls.capilla_a, tipo_sacramento='MATRIMONIO', numero_libro='9', fecha_apertura=date(2020, 1, 1))

        cls.secretario.groups.add(Group.objects.get_or_create(name='SECRETARIO')[0])
        cls.secretario.capillas.set([cls.capilla_a])
        cls.feligres = User.objects.create_user(username='feligres', password='x-no-usada')
        cls.feligres.groups.add(Group.objects.get_or_create(name='FELIGRES')[0])

    def payload(self, bautismo=None):
        return {
            'partida_bautismo': str((bautismo or self.bautismo_a).pk),
            'tipo_anotacion': 'CONFIRMACION',
            'descripcion': 'CONFIRMADO EN 2010',
            'fecha_decreto': '2010-05-01',
            'autorizado_por': {'id': str(self.sacerdote.id)},
        }

    def test_permisos(self):
        self.assertEqual(self.client.post(URL, self.payload(), format='json').status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.feligres)
        self.assertEqual(self.client.post(URL, self.payload(), format='json').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.secretario)
        r = self.client.post(URL, self.payload(self.bautismo_b), format='json')
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_crea_audita_y_es_inmutable(self):
        self.client.force_authenticate(self.secretario)
        r = self.client.post(URL, self.payload(), format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        audit = AuditoriaPartidaModel.objects.get(partida_id=self.bautismo_a.pk)
        self.assertEqual(audit.motivo_justificacion, 'NOTA MARGINAL: CONFIRMACION')
        self.assertEqual(audit.datos_nuevos['nota_marginal']['descripcion'], 'CONFIRMADO EN 2010')
        url = f"{URL}{r.data['id']}/"
        self.assertEqual(self.client.patch(url, {'descripcion': 'X'}, format='json').status_code,
                         status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.get(URL).data['count'], 1)

    def test_valida_400(self):
        self.client.force_authenticate(self.secretario)
        datos = self.payload()
        del datos['autorizado_por']
        self.assertEqual(self.client.post(URL, datos, format='json').status_code, status.HTTP_400_BAD_REQUEST)

    def test_matrimonio_anota_bautismos(self):
        self.client.force_authenticate(self.secretario)
        contrayente = {'apellido_paterno': 'P', 'ci': '1', 'fecha_nacimiento': '1990-01-01'}
        r = self.client.post('/api/sacramentos/matrimonios/', {
            'libro': str(self.libro_matrimonio.id), 'numero_folio': '1', 'numero_partida': '1',
            'fecha_sacramento': '2024-06-01',
            'sacerdote_celebrante': {'id': str(self.sacerdote.id)},
            'novio': {**contrayente, 'nombres': 'NOVIO'}, 'novia': {**contrayente, 'nombres': 'NOVIA', 'ci': '2'},
            'bautismo_novio': str(self.bautismo_a.pk),
        }, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        nota = NotaMarginalModel.objects.get(partida_bautismo=self.bautismo_a)
        self.assertEqual(nota.tipo_anotacion, 'MATRIMONIO')
        self.assertIn('NOVIA', nota.descripcion)
        self.assertEqual(str(nota.partida_origen_id), str(r.data['partida']))
