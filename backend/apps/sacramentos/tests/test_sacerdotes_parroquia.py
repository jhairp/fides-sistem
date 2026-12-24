from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from apps.sacramentos.adapters.secondary.sacerdotes import enlazar_segun_partidas
from apps.sacramentos.models import (
    CapillaModel, LibroSacramentalModel, ParroquiaModel, PartidaBaseModel, PersonaModel, SacerdoteParroquiaModel,
)

URL = '/api/sacramentos/sacerdotes-parroquia/'
BAUTISMOS = '/api/sacramentos/bautismos/'
User = get_user_model()


def sacerdote(nombre):
    return PersonaModel.objects.create(nombres=nombre, apellido_paterno='CURA', tipo_persona='SACERDOTE')


class SacerdotesParroquiaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.trinidad = ParroquiaModel.objects.create(nombre='TRINIDAD')
        cls.vecina = ParroquiaModel.objects.create(nombre='VECINA')
        cls.sede = CapillaModel.objects.create(nombre='SEDE', parroquia=cls.trinidad)
        cls.santuario = CapillaModel.objects.create(nombre='SANTUARIO', parroquia=cls.trinidad)
        cls.capilla_vecina = CapillaModel.objects.create(nombre='VECINA', parroquia=cls.vecina)
        cls.sin_parroquia = CapillaModel.objects.create(nombre='SUELTA')
        cls.propio, cls.vecino, cls.suelto = sacerdote('PROPIO'), sacerdote('VECINO'), sacerdote('SUELTO')
        cls.enlace = cls.propio.parroquias_sacerdote.create(parroquia=cls.trinidad, vinculo='PROPIO')
        cls.vecino.parroquias_sacerdote.create(parroquia=cls.vecina, vinculo='PROPIO')
        cls.u = {}
        for rol in ('ADMINISTRADOR', 'PARROCO', 'RECTOR', 'SACERDOTE', 'SECRETARIO', 'FELIGRES'):
            u = User.objects.create_user(username=rol.lower(), password='x-no-usada')
            u.groups.add(Group.objects.get_or_create(name=rol)[0])
            if rol == 'SACERDOTE':  # pertenece a la parroquia, no a una capilla
                u.persona = cls.propio
                u.save()
            elif rol not in ('ADMINISTRADOR', 'FELIGRES'):
                u.capillas.add(cls.santuario)
            cls.u[rol] = u
        cls.libro = LibroSacramentalModel.objects.create(
            capilla=cls.santuario, tipo_sacramento='BAUTISMO', numero_libro='1', fecha_apertura=date(2020, 1, 1))

    def como(self, rol):
        self.client.force_authenticate(self.u[rol])

    def agregar(self, vinculo, persona=None, parroquia=None, **extra):
        datos = {'parroquia': str((parroquia or self.trinidad).pk), 'vinculo': vinculo, **extra}
        if persona:
            datos['persona'] = str(persona.pk)
        return self.client.post(URL, datos, format='json')

    def opciones(self, capilla):
        return self.client.get(f'{URL}opciones/', {'capilla': str(capilla.pk)})

    def bautismo(self, n='1', metodo='post', url=BAUTISMOS, **sacerdotes):
        return getattr(self.client, metodo)(url, {
            'libro': str(self.libro.pk), 'numero_folio': n, 'numero_partida': n, 'fecha_sacramento': '2024-05-01',
            'bautizado': {'nombres': 'NIÑO', 'apellido_paterno': 'PRUEBA', 'sexo': 'M'},
            'motivo_edicion': {'tipo': 'ERROR_DIGITACION', 'detalle': 'PRUEBA'}, **sacerdotes}, format='json')

    def test_anonimo_401_y_feligres_403(self):
        self.assertEqual(self.client.get(URL).status_code, status.HTTP_401_UNAUTHORIZED)
        self.como('FELIGRES')
        self.assertEqual(self.client.get(URL, {'parroquia': str(self.trinidad.pk)}).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.agregar('INVITADO', self.vecino).status_code, status.HTTP_403_FORBIDDEN)

    def test_propios_solo_administracion_y_parroco_invitados_todo_el_personal(self):
        for rol in ('RECTOR', 'SACERDOTE', 'SECRETARIO'):
            self.como(rol)
            self.assertEqual(self.agregar('PROPIO', self.suelto).status_code, status.HTTP_403_FORBIDDEN, rol)
            self.assertEqual(self.client.delete(f'{URL}{self.enlace.pk}/').status_code, status.HTTP_403_FORBIDDEN, rol)
            r = self.agregar('INVITADO', self.vecino)
            self.assertEqual(r.status_code, status.HTTP_201_CREATED, rol)
            self.assertEqual(r.data['parroquia_origen'], 'VECINA')
            self.assertEqual(self.client.delete(f"{URL}{r.data['id']}/").status_code, status.HTTP_204_NO_CONTENT, rol)
        # Volver a agregarlo reactiva el mismo enlace: nada se borra
        self.assertEqual(SacerdoteParroquiaModel.objects.filter(persona=self.vecino, parroquia=self.trinidad).count(), 1)
        self.como('PARROCO')
        self.assertEqual(self.agregar('PROPIO', self.suelto).status_code, status.HTTP_201_CREATED)

    def test_nadie_cambia_otra_parroquia(self):
        self.como('PARROCO')
        self.assertEqual(self.agregar('INVITADO', self.propio, self.vecina).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(URL, {'parroquia': str(self.vecina.pk)}).data, [])
        self.assertEqual(self.opciones(self.capilla_vecina).status_code, status.HTTP_403_FORBIDDEN)

    def test_validaciones_400(self):
        self.como('ADMINISTRADOR')
        for r in (self.agregar('PROPIO', self.vecino),  # ya es de la vecina
                  self.agregar('INVITADO', self.propio),  # ya está
                  self.agregar('INVITADO'),  # falta el sacerdote
                  self.agregar('INVITADO', nueva={'nombres': 'vecino', 'apellido_paterno': 'cura'}),  # repetido
                  self.client.get(URL), self.client.get(f'{URL}opciones/', {'capilla': 'x'})):
            self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST, r.data)
        r = self.agregar('INVITADO', nueva={'nombres': 'recién', 'apellido_paterno': 'llegado'})
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual(r.data['nombre_completo'], 'RECIÉN LLEGADO')

    def test_agregar_desde_una_partida_con_la_capilla_del_libro(self):
        self.como('SECRETARIO')
        datos = {'capilla': str(self.santuario.pk), 'vinculo': 'INVITADO', 'nueva': {'nombres': 'LUIS', 'apellido_paterno': 'NUEVO'}}
        r = self.client.post(URL, datos, format='json')
        self.assertEqual((r.status_code, r.data.get('parroquia')), (status.HTTP_201_CREATED, self.trinidad.pk))
        self.assertEqual(self.client.post(URL, {**datos, 'vinculo': 'PROPIO', 'nueva': {'nombres': 'X', 'apellido_paterno': 'Y'}},
                                          format='json').status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post(URL, {**datos, 'capilla': str(self.capilla_vecina.pk),
                                                'nueva': {'nombres': 'X', 'apellido_paterno': 'Y'}}, format='json').status_code,
                         status.HTTP_403_FORBIDDEN)
        self.como('ADMINISTRADOR')
        for capilla in ({'capilla': str(self.sin_parroquia.pk)}, {'capilla': None}, {}):
            r = self.client.post(URL, {'vinculo': 'INVITADO', 'persona': str(self.suelto.pk), **capilla}, format='json')
            self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST, r.data)

    def test_capillas_de_la_parroquia_comparten_sacerdotes(self):
        self.como('ADMINISTRADOR')
        for capilla in (self.sede, self.santuario):
            self.assertEqual([o['nombre_completo'] for o in self.opciones(capilla).data], ['PROPIO CURA'])
        self.assertEqual([o['nombre_completo'] for o in self.opciones(self.capilla_vecina).data], ['VECINO CURA'])
        self.assertEqual(len(self.opciones(self.sin_parroquia).data), 3)

    def test_partida_solo_admite_sacerdotes_de_la_parroquia(self):
        self.como('SECRETARIO')
        vecino = {'id': str(self.vecino.pk)}
        r = self.bautismo(sacerdote_celebrante=vecino)
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('padre invitado', r.data['detail'])
        enlace = self.agregar('INVITADO', self.vecino).data['id']
        # El invitado celebra, pero no certifica
        self.assertEqual(self.bautismo(sacerdote_certificador=vecino).status_code, status.HTTP_400_BAD_REQUEST)
        r = self.bautismo(sacerdote_celebrante=vecino, sacerdote_certificador={'id': str(self.propio.pk)})
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        # Quitado de la parroquia, la partida ya registrada lo conserva al editarla
        self.client.delete(f'{URL}{enlace}/')
        r = self.bautismo(metodo='put', url=f"{BAUTISMOS}{r.data['partida']}/", sacerdote_celebrante=vecino)
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)

    def test_sacerdote_nuevo_desde_la_partida_segun_el_rol(self):
        nuevo = {'nueva': {'nombres': 'P. NUEVO'}}
        self.como('SECRETARIO')
        self.assertEqual(self.bautismo(sacerdote_certificador=nuevo).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.bautismo(sacerdote_celebrante=nuevo).status_code, status.HTTP_201_CREATED)
        self.como('PARROCO')
        # El mismo nombre no se registra dos veces, con título o sin él
        self.assertEqual(self.bautismo('2', sacerdote_celebrante={'nueva': {'nombres': 'VECINO CURA'}}).status_code,
                         status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.bautismo('2', sacerdote_celebrante={'nueva': {'nombres': 'P. VECINO CURA'}}).status_code,
                         status.HTTP_400_BAD_REQUEST)
        otro = {'nueva': {'nombres': 'P. NUEVO DOS'}}
        self.assertEqual(self.bautismo('2', sacerdote_certificador=otro).status_code, status.HTTP_201_CREATED)
        self.assertEqual(sorted(SacerdoteParroquiaModel.objects.filter(persona__nombres__startswith='P. NUEVO', parroquia=self.trinidad)
                                .values_list('vinculo', flat=True)), ['INVITADO', 'PROPIO'])

    def test_estado_decide_eventos_pero_no_registros(self):
        def marcar(estado, *personas, parroquia=None):
            return self.client.post(f'{URL}estado/', {'parroquia': str((parroquia or self.trinidad).pk), 'estado': estado,
                                                      'personas': [str(p.pk) for p in personas]}, format='json')
        for rol in ('RECTOR', 'SACERDOTE', 'SECRETARIO', 'FELIGRES'):
            self.como(rol)
            self.assertEqual(marcar('INACTIVO', self.propio).status_code, status.HTTP_403_FORBIDDEN, rol)
        self.como('PARROCO')
        self.assertEqual(marcar('INACTIVO', self.suelto).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(marcar('OTRO', self.propio).status_code, status.HTTP_400_BAD_REQUEST)
        self.agregar('INVITADO', self.vecino)
        self.assertEqual(marcar('INACTIVO', self.vecino).status_code, status.HTTP_403_FORBIDDEN)  # lo decide su parroquia
        self.assertEqual(marcar('INACTIVO', self.vecino, parroquia=self.vecina).status_code, status.HTTP_403_FORBIDDEN)
        for estado in ('INACTIVO', 'FALLECIDO'):
            self.assertEqual(marcar(estado, self.propio).data, {'cambiados': 1})
            self.assertIn({'id': str(self.propio.pk), 'nombre_completo': 'PROPIO CURA', 'vinculo': 'PROPIO', 'estado': estado},
                          self.opciones(self.santuario).data)
        self.assertEqual(self.bautismo(sacerdote_celebrante={'id': str(self.propio.pk)}).status_code, status.HTTP_201_CREATED)
        fila = next(f for f in self.client.get(URL, {'parroquia': str(self.trinidad.pk)}).data if f['persona'] == self.propio.pk)
        self.assertEqual((fila['estado'], fila['registros'], fila['ultimo_registro']), ('FALLECIDO', 1, '2024-05-01'))
        # Por el módulo Personas no se salta esta regla
        self.assertEqual(self.client.patch(f'/api/sacramentos/personas/{self.propio.pk}/', {'estado': 'ACTIVO'}, format='json')
                         .status_code, status.HTTP_403_FORBIDDEN)

    def test_enlazar_segun_partidas(self):
        for n in ('8', '9'):
            PartidaBaseModel.objects.create(libro=self.libro, numero_folio=n, numero_partida=n, sacerdote_celebrante=self.suelto,
                                            fecha_sacramento=date(2000, 1, 1), registrado_por=self.u['ADMINISTRADOR'])
        sin_partidas = sacerdote('EJEMPLO')
        args = (PartidaBaseModel, SacerdoteParroquiaModel)
        self.assertEqual(enlazar_segun_partidas(*args), 1)
        self.assertEqual(enlazar_segun_partidas(*args), 0)
        enlace = self.suelto.parroquias_sacerdote.get()
        self.assertEqual((enlace.parroquia, enlace.vinculo), (self.trinidad, 'PROPIO'))
        self.assertFalse(sin_partidas.parroquias_sacerdote.exists())
