"""Permisos por rol en parroquias, capillas, partidas base, auditoría y roles. Base temporal de tests."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from apps.sacramentos.models import (
    AuditoriaPartidaModel, CapillaModel, LibroSacramentalModel, ParroquiaModel, PartidaBaseModel,
)

User = get_user_model()


def usuario(nombre, rol, capilla=None):
    u = User.objects.create_user(username=nombre, password='x-no-usada')
    u.groups.add(Group.objects.get_or_create(name=rol)[0])
    if capilla:
        u.capillas.add(capilla)
    return u


class PermisosInstitucionTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.parroquia = ParroquiaModel.objects.create(nombre='P1', diocesis='D')
        cls.capilla = CapillaModel.objects.create(nombre='C1', parroquia=cls.parroquia)
        cls.otra = CapillaModel.objects.create(nombre='C2', parroquia=cls.parroquia)
        cls.secretario = usuario('secretario', 'SECRETARIO', cls.capilla)
        cls.rector = usuario('rector', 'RECTOR', cls.capilla)
        cls.parroco = usuario('parroco', 'PARROCO', cls.capilla)
        cls.admin = usuario('admin', 'ADMINISTRADOR')
        libro_otra = LibroSacramentalModel.objects.create(
            capilla=cls.otra, tipo_sacramento='BAUTISMO', numero_libro='1', fecha_apertura='2020-01-01')
        cls.partida_otra = PartidaBaseModel.objects.create(
            libro=libro_otra, numero_folio='1', numero_partida='1', fecha_sacramento='2020-01-01',
            registrado_por=cls.secretario)
        AuditoriaPartidaModel.objects.create(partida=cls.partida_otra, usuario=cls.secretario, accion='CREACION')

    def test_secretario_lee_pero_no_escribe_capillas_ni_parroquias(self):
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.client.get('/api/sacramentos/capillas/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.post('/api/sacramentos/parroquias/', {'nombre': 'X'}).status_code,
                         status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.patch(f'/api/sacramentos/capillas/{self.capilla.id}/', {'telefono': '1'}).status_code,
                         status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.delete(f'/api/sacramentos/capillas/{self.capilla.id}/').status_code,
                         status.HTTP_403_FORBIDDEN)

    def test_rector_edita_su_capilla_pero_no_crea_ni_da_de_baja(self):
        self.client.force_authenticate(self.rector)
        r = self.client.patch(f'/api/sacramentos/capillas/{self.capilla.id}/', {'telefono': '777'})
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.patch(f'/api/sacramentos/capillas/{self.otra.id}/', {'telefono': '1'}).status_code,
                         status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(f'/api/sacramentos/capillas/{self.capilla.id}/').status_code,
                         status.HTTP_403_FORBIDDEN)

    def test_parroco_da_de_baja_capilla_logicamente(self):
        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.client.delete(f'/api/sacramentos/capillas/{self.capilla.id}/').status_code,
                         status.HTTP_200_OK)
        self.capilla.refresh_from_db()
        self.assertEqual(self.capilla.estado, 'INACTIVA')

    def test_partidas_base_solo_lectura_y_por_jurisdiccion(self):
        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.client.get('/api/sacramentos/partidas/').data['count'], 0)
        self.assertEqual(self.client.delete(f'/api/sacramentos/partidas/{self.partida_otra.id}/').status_code,
                         status.HTTP_405_METHOD_NOT_ALLOWED)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get('/api/sacramentos/partidas/').data['count'], 1)

    def test_auditoria_solo_gobierno_y_jurisdiccion(self):
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.client.get('/api/sacramentos/auditorias/').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.rector)
        self.assertEqual(self.client.get('/api/sacramentos/auditorias/').data['count'], 0)
        self.client.force_authenticate(self.admin)
        r = self.client.get('/api/sacramentos/auditorias/')
        self.assertEqual(r.data['count'], 1)
        self.assertIn('FOLIO 1', r.data['results'][0]['ubicacion'])

    def test_solo_superadmin_crea_roles(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post('/api/roles/', {'nombre': 'X'}).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get('/api/roles/').status_code, status.HTTP_200_OK)

    def test_parroco_crea_capilla_solo_en_su_parroquia_y_queda_asignada(self):
        otra_parroquia = ParroquiaModel.objects.create(nombre='P2', diocesis='D')
        self.client.force_authenticate(self.parroco)
        url = '/api/sacramentos/capillas/'
        self.assertEqual(self.client.post(url, {'nombre': 'X', 'parroquia': str(otra_parroquia.id)}).status_code,
                         status.HTTP_403_FORBIDDEN)
        r = self.client.post(url, {'nombre': 'NUEVA', 'parroquia': str(self.parroquia.id)})
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertTrue(self.parroco.capillas.filter(nombre='NUEVA').exists())
        # y solo edita la parroquia de sus capillas
        self.assertEqual(self.client.patch(f'/api/sacramentos/parroquias/{otra_parroquia.id}/', {'telefono': '1'}).status_code,
                         status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post('/api/sacramentos/parroquias/', {'nombre': 'P3'}).status_code,
                         status.HTTP_403_FORBIDDEN)

    def test_rector_no_da_de_baja_por_patch(self):
        self.client.force_authenticate(self.rector)
        r = self.client.patch(f'/api/sacramentos/capillas/{self.capilla.id}/', {'estado': 'INACTIVA'})
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_libros_filtros_y_total_partidas(self):
        self.client.force_authenticate(self.admin)
        r = self.client.get('/api/sacramentos/libros/', {'all': 'true', 'capilla': str(self.otra.id), 'estado': 'abierto'})
        self.assertEqual(len(r.data), 1)
        self.assertEqual(r.data[0]['total_partidas'], 1)
        self.assertEqual(len(self.client.get('/api/sacramentos/libros/', {'all': 'true', 'estado': 'CERRADO'}).data), 0)

    def test_asignacion_de_capillas_a_usuarios(self):
        url = '/api/auth/users/'
        base = {'email': '', 'password': 'Clave-Segura-123', 'nombres': 'ANA', 'apellido_paterno': 'LOPEZ'}
        self.client.force_authenticate(self.parroco)
        # secretario: una sola capilla
        r = self.client.post(url, {**base, 'username': 'sec2', 'role': 'SECRETARIO',
                                   'capillas': [str(self.capilla.id), str(self.otra.id)]}, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        # parroco no asigna capillas fuera de su jurisdiccion
        r = self.client.post(url, {**base, 'username': 'rec1', 'role': 'RECTOR',
                                   'capillas': [str(self.otra.id)]}, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('capillas', r.data)
        # el rector siempre tiene capilla: ni se crea sin ella ni se le quita
        self.client.force_authenticate(self.admin)
        r = self.client.post(url, {**base, 'username': 'rec2', 'role': 'RECTOR'}, format='json')
        self.assertEqual((r.status_code, list(r.data)), (status.HTTP_400_BAD_REQUEST, ['capillas']))
        r = self.client.patch(f'{url}{self.rector.id}/', {'capillas': []}, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        r = self.client.post(url, {**base, 'username': 'rec3', 'role': 'RECTOR', 'capillas': [str(self.otra.id)]}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        # y es sacerdote de la parroquia de su capilla
        rector = User.objects.get(username='rec3')
        self.assertEqual((rector.persona.tipo_persona, rector.parroquia_sacerdote), ('SACERDOTE', self.otra.parroquia))
        self.assertEqual(rector.capillas.get(), self.otra)

    def test_nadie_desactiva_ni_edita_cuentas_de_su_rango_o_superior(self):
        def intentar(actor, objetivo):
            self.client.force_authenticate(actor)
            url = f'/api/auth/users/{objetivo.pk}/'
            codigos = [self.client.post(f'{url}toggle_active/').status_code, self.client.delete(url).status_code,
                       self.client.patch(url, {'email': f'n{objetivo.pk}@x.local'}, format='json').status_code]
            objetivo.refresh_from_db()
            return codigos, objetivo.is_active
        otro_rector = usuario('rector2', 'RECTOR', self.capilla)
        otro_admin = usuario('admin2', 'ADMINISTRADOR')
        jefe = User.objects.create_superuser('jefe', password='x')
        for actor, objetivo in ((self.rector, self.parroco), (self.rector, otro_rector), (self.admin, otro_admin), (self.admin, jefe)):
            self.assertEqual(intentar(actor, objetivo), ([status.HTTP_403_FORBIDDEN] * 3, True), (actor, objetivo))
        for actor, objetivo in ((self.rector, self.secretario), (self.parroco, self.rector), (self.admin, self.parroco)):
            self.assertEqual(intentar(actor, objetivo), ([status.HTTP_200_OK] * 3, False), (actor, objetivo))

    def test_cuenta_de_sacerdote_pertenece_a_la_parroquia(self):
        url = '/api/auth/users/'
        ajena = ParroquiaModel.objects.create(nombre='P2')
        base = {'password': 'Clave-Segura-123', 'nombres': 'ANA', 'apellido_paterno': 'LOPEZ', 'role': 'SACERDOTE'}
        crear = lambda n, **extra: self.client.post(url, {**base, 'username': n, 'email': f'{n}@x.local', **extra}, format='json')  # noqa: E731
        self.client.force_authenticate(self.parroco)
        for extra, campo in (({}, 'parroquia'), ({'parroquia': str(ajena.id)}, 'parroquia'),
                             ({'parroquia': str(self.parroquia.id), 'capillas': [str(self.capilla.id)]}, 'capillas')):
            r = crear('s1', **extra)
            self.assertEqual((r.status_code, list(r.data)), (status.HTTP_400_BAD_REQUEST, [campo]))
        r = crear('s1', parroquia=str(self.parroquia.id))
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        sac = User.objects.get(username='s1')
        self.assertEqual((sac.parroquia_sacerdote, sac.persona.tipo_persona), (self.parroquia, 'SACERDOTE'))
        fila = next(u for u in self.client.get(url).data['results'] if u['username'] == 's1')
        self.assertEqual((fila['parroquia']['nombre'], fila['capillas']), ('P1', []))
        self.assertEqual(crear('s2', parroquia=str(self.parroquia.id)).status_code, status.HTTP_400_BAD_REQUEST)  # ya registrado

        # registros de todas las capillas de la parroquia; nada interno de una capilla
        self.client.force_authenticate(User.objects.get(pk=sac.pk))
        capillas = self.client.get('/api/sacramentos/capillas/', {'all': 'true'}).data
        self.assertEqual({c['nombre'] for c in capillas}, {'C1', 'C2'})
        self.assertEqual(self.client.get('/api/sacramentos/partidas/').data['count'], 1)
        for ruta in ('sacramentos/estadisticas', 'liturgia/eventos', 'liturgia/reservas', 'liturgia/pagos', 'liturgia/bloqueos',
                     'liturgia/horarios-atencion', 'liturgia/horarios-misa', 'liturgia/tipos-evento-capilla',
                     'contabilidad/movimientos'):
            self.assertEqual(self.client.get(f'/api/{ruta}/').status_code, status.HTTP_403_FORBIDDEN, ruta)

        # si pasa a rector, trabaja solo en su capilla y ve su información interna
        self.client.force_authenticate(self.admin)
        r = self.client.patch(f'{url}{sac.pk}/', {'role': 'RECTOR', 'capillas': [str(self.otra.id)]}, format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)
        self.client.force_authenticate(User.objects.get(pk=sac.pk))
        self.assertEqual(self.client.get('/api/sacramentos/estadisticas/').data['totales']['bautismos'], 1)
        for ruta in ('liturgia/eventos', 'liturgia/reservas', 'contabilidad/movimientos'):
            self.assertEqual(self.client.get(f'/api/{ruta}/').status_code, status.HTTP_200_OK, ruta)
        # y al volver a sacerdote pierde la capilla
        self.client.force_authenticate(self.admin)
        r = self.client.patch(f'{url}{sac.pk}/', {'role': 'SACERDOTE'}, format='json')
        self.assertEqual((r.status_code, sac.capillas.count()), (status.HTTP_200_OK, 0))

    def test_estadisticas_por_jurisdiccion(self):
        self.client.force_authenticate(self.admin)
        r = self.client.get('/api/sacramentos/estadisticas/')
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data['totales']['bautismos'], 1)
        self.assertEqual(r.data['por_anio'], [{'anio': 2020, 'BAUTISMO': 1}])
        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.client.get('/api/sacramentos/estadisticas/').data['totales']['bautismos'], 0)

    def test_feligres_sin_dashboard_ni_capilla(self):
        self.client.force_authenticate(usuario('fel', 'FELIGRES'))
        self.assertEqual(self.client.get('/api/sacramentos/estadisticas/').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.admin)
        url = '/api/auth/users/'
        base = {'email': '', 'password': 'Clave-Segura-123', 'nombres': 'ANA', 'apellido_paterno': 'LOPEZ', 'role': 'FELIGRES'}
        r = self.client.post(url, {**base, 'username': 'fel2', 'capillas': [str(self.capilla.id)]}, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('capillas', r.data)
        r = self.client.post(url, {**base, 'username': 'fel3'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        # un usuario que pasa a FELIGRES pierde sus capillas
        sac = usuario('sac9', 'SACERDOTE', self.capilla)
        r = self.client.patch(f'{url}{sac.id}/', {'role': 'FELIGRES'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)
        self.assertEqual(sac.capillas.count(), 0)
