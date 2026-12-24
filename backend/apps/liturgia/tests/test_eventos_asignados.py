"""Eventos asignados: cada evento va al rector de su capilla (en la sede, al párroco). Base temporal de tests."""
from rest_framework import status
from rest_framework.test import APITestCase

from apps.liturgia.models import EventoLiturgicoModel
from apps.liturgia.tests.test_eventos import URL, manana, usuario
from apps.liturgia.tests.utils import catalogo, oferta
from apps.sacramentos.models import CapillaModel, ParroquiaModel, PersonaModel

ASIGNADOS = '/api/liturgia/eventos-asignados/'
RESERVAS = '/api/liturgia/reservas/'


class CleroTestCase(APITestCase):
    """Sede con párroco y rector, santuario con rector y un sacerdote sin capilla."""

    @classmethod
    def setUpTestData(cls):
        cls.parroquia = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        cls.sede = CapillaModel.objects.create(nombre='SEDE', parroquia=cls.parroquia, es_sede_principal=True)
        cls.santuario = CapillaModel.objects.create(nombre='SANTUARIO', parroquia=cls.parroquia)
        cls.sola = CapillaModel.objects.create(nombre='SOLA', parroquia=cls.parroquia)
        catalogo()
        cls.admin = usuario('admin', 'ADMINISTRADOR')
        cls.parroco = cls.clero('parroco', 'PARROCO', cls.sede)
        cls.parroco.capillas.add(cls.santuario)
        cls.rector_sede = cls.clero('rsede', 'RECTOR', cls.sede)
        cls.rector = cls.clero('rector', 'RECTOR', cls.santuario)
        cls.sacerdote = cls.clero('sacerdote', 'SACERDOTE')

    @classmethod
    def clero(cls, nombre, rol, capilla=None):
        u = usuario(nombre, rol, capilla)
        u.persona = PersonaModel.objects.create(nombres=nombre.upper(), apellido_paterno='CURA', tipo_persona='SACERDOTE')
        u.persona.parroquias_sacerdote.create(parroquia=cls.parroquia, vinculo='PROPIO')
        u.save()
        return u

    def crear(self, capilla, hora=8, codigo='MISA_DIFUNTO', **extra):
        self.client.force_authenticate(self.admin)
        r = self.client.post(URL, {'capilla': str(capilla.pk), 'tipo_evento_capilla': oferta(capilla, codigo),
                                   'fecha_hora_inicio': manana(hora).isoformat(), **extra}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        return r.data

    def mios(self, quien):
        self.client.force_authenticate(quien)
        r = self.client.get(ASIGNADOS)
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        return r.data


class EventosAsignadosTests(CleroTestCase):
    def test_permisos_y_solo_lectura(self):
        self.assertEqual(self.client.get(ASIGNADOS).status_code, status.HTTP_401_UNAUTHORIZED)
        for rol in ('SECRETARIO', 'FELIGRES'):
            self.client.force_authenticate(usuario(rol.lower(), rol))
            self.assertEqual(self.client.get(ASIGNADOS).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.sacerdote)
        for metodo in ('post', 'delete'):
            self.assertEqual(getattr(self.client, metodo)(ASIGNADOS).status_code, 405)

    def test_va_al_rector_y_en_la_sede_al_parroco(self):
        self.assertEqual(self.crear(self.santuario)['sacerdote'], self.rector.persona_id)
        self.assertEqual(self.crear(self.sede)['sacerdote'], self.parroco.persona_id)
        self.assertIsNone(self.crear(self.sola)['sacerdote'])
        self.assertEqual([e['capilla_nombre'] for e in self.mios(self.rector)], ['SANTUARIO'])
        self.assertEqual([e['capilla_nombre'] for e in self.mios(self.parroco)], ['SEDE'])
        self.assertEqual(self.mios(self.sacerdote), [])
        # Sin párroco en la sede, al rector de la sede
        self.parroco.is_active = False
        self.parroco.save()
        self.assertEqual(self.crear(self.sede, 10)['sacerdote'], self.rector_sede.persona_id)

    def test_si_el_rector_celebra_en_otra_capilla_sigue_el_parroco(self):
        self.crear(self.sola, sacerdote=str(self.rector.persona_id))
        self.assertEqual(self.crear(self.santuario)['sacerdote'], self.parroco.persona_id)
        self.assertEqual(self.crear(self.sede)['sacerdote'], self.rector_sede.persona_id)

    def test_reserva_del_feligres_llega_al_rector_sin_datos_del_solicitante(self):
        self.client.force_authenticate(usuario('fiel', 'FELIGRES'))
        CapillaModel.objects.filter(pk=self.santuario.pk).update(whatsapp='70000000', telefono='2222222', direccion='X')
        r = self.client.post(RESERVAS, {
            'capilla': str(self.santuario.pk), 'tipo_evento_capilla': oferta(self.santuario, 'MISA_DIFUNTO'),
            'fecha_hora_inicio': manana(8).isoformat(), 'intencion': 'POR SU ALMA', 'solicitante_nombre': 'ANA',
            'solicitante_telefono': '71111111'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        evento, = self.mios(self.rector)
        self.assertTrue(evento['por_confirmar'])
        self.assertEqual(evento['intenciones'], [{'intencion': 'POR SU ALMA', 'cantidad': 1, 'confirmada': False}])
        self.assertFalse({'saldo', 'precio', 'estado_pago', 'observaciones'} & set(evento))
        EventoLiturgicoModel.objects.update(estado='CANCELADO')
        self.assertEqual(self.mios(self.rector), [])

    def test_inactivo_no_recibe_eventos_y_con_eventos_no_se_da_de_baja(self):
        def baja(u):
            self.client.force_authenticate(self.admin)
            return self.client.post('/api/sacramentos/sacerdotes-parroquia/estado/', {
                'parroquia': str(self.parroquia.pk), 'personas': [str(u.persona_id)], 'estado': 'INACTIVO'}, format='json')
        self.crear(self.santuario)
        r = baja(self.rector)
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('RECTOR CURA', str(r.data))
        EventoLiturgicoModel.objects.update(estado='CANCELADO')
        self.assertEqual(baja(self.rector).status_code, status.HTTP_200_OK)
        self.assertEqual(self.crear(self.santuario)['sacerdote'], self.parroco.persona_id)
        r = self.client.post(URL, {'capilla': str(self.santuario.pk), 'tipo_evento_capilla': oferta(self.santuario, 'MISA'),
                                   'fecha_hora_inicio': manana(12).isoformat(), 'sacerdote': str(self.rector.persona_id)}, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('no está activo', r.data['detail'])
