"""Intercambio de eventos entre sacerdotes: uno pide y el otro confirma. Base temporal de tests."""
from datetime import timedelta

from rest_framework import status

from apps.liturgia.models import EventoLiturgicoModel, IntercambioEventoModel
from apps.liturgia.tests.test_eventos import usuario
from apps.liturgia.tests.test_eventos_asignados import ASIGNADOS, CleroTestCase
from apps.sacramentos.models import ParroquiaModel, PersonaModel

URL = '/api/liturgia/intercambios/'


class IntercambiosTests(CleroTestCase):
    def setUp(self):
        self.evento = self.crear(self.santuario)['id']

    def pedir(self, a, quien=None, evento=None, mensaje=''):
        self.client.force_authenticate(quien or self.rector)
        return self.client.post(f'{ASIGNADOS}{evento or self.evento}/intercambiar/',
                                {'sacerdote': str(a.persona_id), 'mensaje': mensaje}, format='json')

    def avisos(self, quien):
        self.client.force_authenticate(quien)
        r = self.client.get(URL)
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        return r.data

    def responder(self, quien, accion, pk=None):
        self.client.force_authenticate(quien)
        return self.client.post(f'{URL}{pk or IntercambioEventoModel.objects.latest("created_at").pk}/{accion}/')

    def celebrante(self):
        return EventoLiturgicoModel.objects.get(pk=self.evento).sacerdote_id

    def test_permisos_de_intercambios(self):
        self.client.force_authenticate(self.rector)
        self.assertEqual(self.client.delete(URL).status_code, 405)
        for rol in ('SECRETARIO', 'FELIGRES'):
            u = usuario(f'x{rol}', rol)
            self.client.force_authenticate(u)
            self.assertEqual(self.client.get(URL).status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(self.client.post(f'{ASIGNADOS}{self.evento}/intercambiar/').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(URL).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_pedir_y_aceptar_cambia_al_sacerdote_y_avisa(self):
        r = self.pedir(self.sacerdote, mensaje='tengo un viaje')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual(r.data['intercambio']['sacerdote'], 'SACERDOTE CURA')
        self.assertEqual(self.celebrante(), self.rector.persona_id)  # hasta que el otro confirme, sigue siendo suyo
        aviso, = self.avisos(self.sacerdote)['recibidos']
        self.assertEqual((aviso['solicitante_nombre'], aviso['mensaje'], aviso['evento']['capilla_nombre']),
                         ('RECTOR CURA', 'TENGO UN VIAJE', 'SANTUARIO'))
        self.assertEqual(self.responder(self.sacerdote, 'aceptar').status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.celebrante(), self.sacerdote.persona_id)
        self.assertEqual(self.mios(self.rector), [])
        self.assertEqual(self.mios(self.sacerdote)[0]['recibido_de'], 'RECTOR CURA')
        self.assertEqual([r['estado'] for r in self.avisos(self.rector)['respuestas']], ['ACEPTADO'])
        self.client.post(f'{URL}vistos/')
        self.assertEqual(self.avisos(self.rector)['respuestas'], [])
        self.assertEqual(self.responder(self.sacerdote, 'aceptar').status_code, status.HTTP_400_BAD_REQUEST)

    def nuevos(self, quien):
        return [e['id'] for e in self.avisos(quien)['nuevos']]

    def ver(self, quien, *ids):
        self.client.force_authenticate(quien)
        return self.client.post(f'{URL}eventos-vistos/', {'eventos': list(ids)}, format='json').status_code

    def test_evento_registrado_avisa_al_sacerdote_asignado_hasta_que_lo_ve(self):
        self.assertEqual(self.nuevos(self.rector), [self.evento])
        self.assertEqual(self.nuevos(self.parroco), [])
        self.ver(self.parroco, self.evento)  # ajeno: no cambia nada
        self.assertEqual(self.nuevos(self.rector), [self.evento])
        self.assertEqual([self.ver(self.rector, self.evento) for _ in range(2)], [status.HTTP_204_NO_CONTENT] * 2)
        self.assertEqual(self.nuevos(self.rector), [])
        self.assertEqual(self.ver(self.rector), status.HTTP_400_BAD_REQUEST)
        # Si el personal lo reasigna, se avisa al nuevo; quien lo acepta por intercambio ya lo sabe
        EventoLiturgicoModel.objects.filter(pk=self.evento).update(sacerdote=self.parroco.persona)
        self.assertEqual(self.nuevos(self.parroco), [self.evento])
        self.pedir(self.sacerdote, quien=self.parroco)
        self.responder(self.sacerdote, 'aceptar')
        self.assertEqual((self.nuevos(self.parroco), self.nuevos(self.sacerdote)), ([], []))

    def test_no_avisa_lo_propio_lo_cancelado_ni_lo_pasado(self):
        eventos = EventoLiturgicoModel.objects.filter(pk=self.evento)
        original = eventos.values('registrado_por', 'estado', 'fecha_hora_inicio', 'fecha_hora_fin').get()
        ayer = original['fecha_hora_inicio'] - timedelta(days=3)
        for cambio in ({'registrado_por': self.rector}, {'estado': 'CANCELADO'},
                       {'fecha_hora_inicio': ayer, 'fecha_hora_fin': ayer + timedelta(hours=1)}):
            eventos.update(**cambio)
            self.assertEqual(self.nuevos(self.rector), [], cambio)
            eventos.update(**original)
        self.assertEqual(self.nuevos(self.rector), [self.evento])

    def test_rechazar_y_retirar_no_cambian_nada(self):
        self.pedir(self.sacerdote)
        self.assertEqual(self.pedir(self.parroco).status_code, status.HTTP_400_BAD_REQUEST)  # uno a la vez
        self.responder(self.sacerdote, 'rechazar')
        self.assertEqual([r['estado'] for r in self.avisos(self.rector)['respuestas']], ['RECHAZADO'])
        self.assertEqual(self.pedir(self.parroco).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.responder(self.rector, 'retirar').status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.avisos(self.parroco)['recibidos'], [])
        self.assertEqual(self.responder(self.parroco, 'aceptar').status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.celebrante(), self.rector.persona_id)

    def test_nadie_toca_lo_ajeno(self):
        self.assertEqual(self.pedir(self.parroco, quien=self.sacerdote).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(f'{ASIGNADOS}{self.evento}/sacerdotes/').status_code, status.HTTP_404_NOT_FOUND)
        self.pedir(self.sacerdote)
        for quien, accion in ((self.rector, 'aceptar'), (self.parroco, 'aceptar'), (self.parroco, 'rechazar'), (self.sacerdote, 'retirar')):
            self.assertEqual(self.responder(quien, accion).status_code, status.HTTP_404_NOT_FOUND, accion)

    def test_a_quien_se_puede_pedir(self):
        otra = ParroquiaModel.objects.create(nombre='OTRA')
        ajeno, inactivo = usuario('ajeno', 'SACERDOTE'), self.clero('inactivo', 'SACERDOTE')
        ajeno.persona = PersonaModel.objects.create(nombres='AJENO', apellido_paterno='CURA', tipo_persona='SACERDOTE')
        ajeno.save()
        ajeno.persona.parroquias_sacerdote.create(parroquia=otra, vinculo='PROPIO')
        PersonaModel.objects.filter(pk=inactivo.persona_id).update(estado='INACTIVO')
        self.crear(self.sede)  # a la misma hora: ocupa al párroco
        self.client.force_authenticate(self.rector)
        r = self.client.get(f'{ASIGNADOS}{self.evento}/sacerdotes/')
        self.assertEqual([(d['nombre'], d['ocupado']) for d in r.data],
                         [('PARROCO CURA', True), ('RSEDE CURA', False), ('SACERDOTE CURA', False)])
        for quien in (ajeno, inactivo, self.parroco, self.rector):
            self.assertEqual(self.pedir(quien).status_code, status.HTTP_400_BAD_REQUEST, quien.username)

    def test_pedido_caduca_si_el_personal_reasigna_o_el_otro_se_ocupa(self):
        self.pedir(self.sacerdote)
        self.crear(self.sede, sacerdote=str(self.sacerdote.persona_id))
        r = self.responder(self.sacerdote, 'aceptar')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('otro evento a esa hora', r.data['detail'])
        EventoLiturgicoModel.objects.filter(pk=self.evento).update(sacerdote=self.rector_sede.persona)
        self.assertEqual(self.avisos(self.sacerdote)['recibidos'], [])
        self.assertEqual(self.responder(self.sacerdote, 'rechazar').status_code, status.HTTP_400_BAD_REQUEST)
        # El nuevo celebrante puede pedir otro intercambio
        self.assertEqual(self.pedir(self.parroco, quien=self.rector_sede).status_code, status.HTTP_201_CREATED)
