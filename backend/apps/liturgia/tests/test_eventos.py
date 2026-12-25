"""Eventos litúrgicos: permisos, choques de horario, cancelación. Base temporal de tests."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from apps.liturgia.models import EventoLiturgicoModel, TipoEventoCapillaModel
from apps.liturgia.tests.utils import catalogo, oferta
from apps.sacramentos.models import CapillaModel, ParroquiaModel, PersonaModel

URL = '/api/liturgia/eventos/'
LP = ZoneInfo('America/La_Paz')
User = get_user_model()


def usuario(nombre, rol, capilla=None):
    u = User.objects.create_user(username=nombre, password='x-no-usada')
    u.groups.add(Group.objects.get_or_create(name=rol)[0])
    if capilla:
        u.capillas.add(capilla)
    return u


def manana(hora, minuto=0):
    d = datetime.now(LP) + timedelta(days=1)
    return d.replace(hour=hora, minute=minuto, second=0, microsecond=0)


class EventoTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        cls.capilla = CapillaModel.objects.create(nombre='C1', parroquia=parroquia)
        cls.otra = CapillaModel.objects.create(nombre='C2', parroquia=parroquia)
        catalogo()
        cls.secretario = usuario('secretario', 'SECRETARIO', cls.capilla)
        cls.parroco = usuario('parroco', 'PARROCO', cls.capilla)
        cls.feligres = usuario('feligres', 'FELIGRES')
        cls.padre = PersonaModel.objects.create(nombres='JUAN', apellido_paterno='CURA', tipo_persona='SACERDOTE')
        cls.padre.parroquias_sacerdote.create(parroquia=parroquia, vinculo='INVITADO')

    def payload(self, **extra):
        capilla = extra.get('capilla', str(self.capilla.id))
        return {'capilla': capilla, 'tipo_evento_capilla': oferta(capilla, 'MISA_DIFUNTO'), 'titulo': 'misa de difuntos',
                'intencion': 'por el alma de x', 'fecha_hora_inicio': manana(8).isoformat(),
                'duracion_minutos': 60, 'sacerdote': str(self.padre.id), **extra}

    def crear(self, **extra):
        return self.client.post(URL, self.payload(**extra), format='json')

    def test_anonimo_401_y_feligres_403_al_crear(self):
        self.assertEqual(self.client.get(URL).status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.feligres)
        self.assertEqual(self.crear().status_code, status.HTTP_403_FORBIDDEN)

    def test_secretario_crea_en_su_capilla_y_no_en_otra(self):
        self.client.force_authenticate(self.secretario)
        r = self.crear()
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual(r.data['titulo'], 'MISA DE DIFUNTOS')
        self.assertEqual(self.crear(capilla=str(self.otra.id), fecha_hora_inicio=manana(15).isoformat()).status_code,
                         status.HTTP_403_FORBIDDEN)

    def test_choque_en_capilla_y_de_sacerdote(self):
        self.client.force_authenticate(self.secretario)
        self.crear()
        r = self.crear(fecha_hora_inicio=manana(8, 30).isoformat(), sacerdote=None, tipo_evento_capilla=oferta(self.capilla, 'MATRIMONIO'))
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Choque de horario', r.data['detail'])
        # mismo sacerdote en otra capilla a la misma hora (admin puede crear en cualquier capilla)
        self.client.force_authenticate(usuario('admin', 'ADMINISTRADOR'))
        r = self.crear(capilla=str(self.otra.id), fecha_hora_inicio=manana(8, 30).isoformat(),
                       tipo_evento_capilla=oferta(self.otra, 'MATRIMONIO'))
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        # justo al terminar no choca
        self.assertEqual(self.crear(fecha_hora_inicio=manana(9).isoformat()).status_code, status.HTTP_201_CREATED)

    def test_sacerdote_de_otra_parroquia_se_rechaza_y_el_ya_asignado_se_conserva(self):
        self.client.force_authenticate(self.secretario)
        ajeno = PersonaModel.objects.create(nombres='OTRO', apellido_paterno='CURA', tipo_persona='SACERDOTE')
        r = self.crear(sacerdote=str(ajeno.id))
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('no pertenece a la parroquia', r.data['detail'])
        eid = self.crear().data['id']
        self.padre.parroquias_sacerdote.update(estado='INACTIVO')
        r = self.client.patch(f'{URL}{eid}/', {'titulo': 'OTRO TÍTULO'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)

    def test_no_celebrar_evento_futuro_y_validacion_400(self):
        self.client.force_authenticate(self.secretario)
        eid = self.crear().data['id']
        r = self.client.patch(f'{URL}{eid}/', {'estado': 'CELEBRADO'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.post(URL, {'titulo': 'MISA'}, format='json').status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_cancela_solo_gobierno_y_libera_horario(self):
        self.client.force_authenticate(self.secretario)
        eid = self.crear().data['id']
        self.assertEqual(self.client.delete(f'{URL}{eid}/').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.parroco)
        r = self.client.post(f'{URL}{eid}/cancelar/', {'motivo': 'lluvia'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data['estado'], 'CANCELADO')
        self.assertTrue(EventoLiturgicoModel.objects.filter(pk=eid).exists())
        self.assertEqual(self.crear().status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.client.patch(f'{URL}{eid}/', {'titulo': 'x'}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)

    def test_feligres_ve_horarios_sin_intencion(self):
        self.client.force_authenticate(self.secretario)
        self.crear()
        self.client.force_authenticate(self.feligres)
        r = self.client.get(URL, {'desde': manana(0).date().isoformat()})
        self.assertEqual(len(r.data), 1)
        self.assertNotIn('intencion', r.data[0])
        self.assertNotIn('solicitante', r.data[0])

    def test_expone_tipo_y_precio_y_usa_valores_del_tipo(self):
        self.client.force_authenticate(self.secretario)
        p = self.payload(titulo='')
        del p['duracion_minutos']
        r = self.client.post(URL, p, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual((r.data['tipo_codigo'], r.data['tipo_nombre'], r.data['precio']),
                         ('MISA_DIFUNTO', 'MISA DE DIFUNTO', '120.00'))
        self.assertEqual(r.data['titulo'], 'MISA DE DIFUNTO')
        self.assertEqual(r.data['duracion_minutos'], 60)

    def test_tipo_no_ofrecido_en_la_capilla_400(self):
        self.client.force_authenticate(usuario('admin', 'ADMINISTRADOR'))
        # oferta de otra capilla
        r = self.crear(tipo_evento_capilla=oferta(self.otra, 'MISA_DIFUNTO'))
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('no se ofrece', r.data['detail'])
        # oferta dada de baja en la capilla: no se puede elegir...
        eid = self.crear().data['id']
        TipoEventoCapillaModel.objects.filter(pk=oferta(self.capilla, 'MISA_DIFUNTO')).update(estado='INACTIVO')
        r = self.crear(fecha_hora_inicio=manana(15).isoformat())
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('no está activo', r.data['detail'])
        # ...pero el evento que ya la usa se puede seguir editando
        self.assertEqual(self.client.patch(f'{URL}{eid}/', {'titulo': 'otro'}, format='json').status_code,
                         status.HTTP_200_OK)

    def test_filtro_por_codigo_de_tipo(self):
        self.client.force_authenticate(self.secretario)
        self.crear()
        desde = manana(0).date().isoformat()
        self.assertEqual(len(self.client.get(URL, {'desde': desde, 'tipo': 'misa_difunto'}).data), 1)
        self.assertEqual(len(self.client.get(URL, {'desde': desde, 'tipo': 'MISA'}).data), 0)

    def test_lista_por_jurisdiccion(self):
        self.client.force_authenticate(self.secretario)
        self.crear()
        otro = usuario('sec2', 'SECRETARIO', self.otra)
        self.client.force_authenticate(otro)
        self.assertEqual(len(self.client.get(URL, {'desde': manana(0).date().isoformat()}).data), 0)


class SeedEventosTests(APITestCase):
    def test_seed_crea_eventos_y_es_idempotente(self):
        from django.core.management import call_command
        from io import StringIO
        parroquia = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        catalogo()
        oferta(CapillaModel.objects.create(nombre='C1', parroquia=parroquia), 'MISA')
        User.objects.create_superuser('root', password='x-no-usada')
        call_command('seed_eventos', stdout=StringIO())
        total = EventoLiturgicoModel.objects.count()
        self.assertGreater(total, 10)
        call_command('seed_eventos', stdout=StringIO())
        self.assertEqual(EventoLiturgicoModel.objects.count(), total)
