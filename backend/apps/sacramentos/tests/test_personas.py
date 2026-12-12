"""Pruebas de personas (Fase 1.3): baja lógica, permisos y aviso de duplicados. Base temporal de tests."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from apps.sacramentos.models import PersonaModel

URL = '/api/sacramentos/personas/'
User = get_user_model()


def usuario(nombre, rol):
    u = User.objects.create_user(username=nombre, password='x-no-usada')
    u.groups.add(Group.objects.get_or_create(name=rol)[0])
    return u


class PersonaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.secretario = usuario('secretario', 'SECRETARIO')
        cls.parroco = usuario('parroco', 'PARROCO')
        cls.feligres = usuario('feligres', 'FELIGRES')
        cls.persona = PersonaModel.objects.create(
            nombres='JUAN', apellido_paterno='PEREZ', ci='123', fecha_nacimiento='1990-01-01')

    def test_anonimo_401_y_feligres_no_ve_ni_crea(self):
        self.assertEqual(self.client.get(URL).status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.feligres)
        self.assertEqual(self.client.get(URL).data['count'], 0)
        r = self.client.post(URL, {'nombres': 'X', 'apellido_paterno': 'Y'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_crear_requiere_campos_400(self):
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.client.post(URL, {'nombres': 'X'}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)

    def test_delete_es_baja_logica_solo_gobierno(self):
        url = f'{URL}{self.persona.id}/'
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.parroco)
        r = self.client.delete(url)
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.persona.refresh_from_db()
        self.assertEqual(self.persona.estado, 'INACTIVO')
        self.assertEqual(self.client.get(URL, {'estado': 'activo'}).data['count'], 0)

    def test_secretario_marca_fallecido(self):
        self.client.force_authenticate(self.secretario)
        r = self.client.patch(f'{URL}{self.persona.id}/', {'estado': 'FALLECIDO'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(PersonaModel.objects.get(pk=self.persona.id).estado, 'FALLECIDO')
        r = self.client.patch(f'{URL}{self.persona.id}/', {'estado': 'INACTIVO'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_posibles_duplicados(self):
        self.client.force_authenticate(self.secretario)
        url = f'{URL}posibles_duplicados/'
        self.assertEqual(len(self.client.get(url, {'ci': '123'}).data), 1)
        self.assertEqual(len(self.client.get(url, {'nombres': 'juan', 'apellido_paterno': 'perez',
                                                    'fecha_nacimiento': '1990-01-01'}).data), 1)
        self.assertEqual(len(self.client.get(url, {'ci': '999'}).data), 0)
        self.assertEqual(len(self.client.get(url, {'ci': '123', 'excluir': str(self.persona.id)}).data), 0)
        # Solo avisa: crear igual es posible (no fusiona)
        r = self.client.post(URL, {'nombres': 'JUAN', 'apellido_paterno': 'PEREZ', 'ci': '123'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(PersonaModel.objects.filter(ci='123').count(), 2)
