"""Pruebas de integración de escritura de bautismos (B1). Usan solo la base temporal de tests."""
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
    PersonaModel,
)

URL = '/api/sacramentos/bautismos/'
User = get_user_model()


class BautismoEscrituraTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia = ParroquiaModel.objects.create(nombre='PARROQUIA PRUEBA')
        cls.capilla_a = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA A')
        cls.capilla_b = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA B')
        cls.libro_a = LibroSacramentalModel.objects.create(
            capilla=cls.capilla_a, tipo_sacramento='BAUTISMO', numero_libro='1', fecha_apertura=date(2020, 1, 1))
        cls.libro_b = LibroSacramentalModel.objects.create(
            capilla=cls.capilla_b, tipo_sacramento='BAUTISMO', numero_libro='1', fecha_apertura=date(2020, 1, 1))
        cls.sacerdote = PersonaModel.objects.create(nombres='P. PRUEBA', apellido_paterno='X', tipo_persona='SACERDOTE')
        cls.sacerdote.parroquias_sacerdote.create(parroquia=parroquia, vinculo='PROPIO')

        def usuario(nombre, rol, capillas=()):
            u = User.objects.create_user(username=nombre, password='x-no-usada')
            u.groups.add(Group.objects.get_or_create(name=rol)[0])
            u.capillas.set(capillas)
            return u

        cls.secretario = usuario('secretario', 'SECRETARIO', [cls.capilla_a])
        cls.parroco = usuario('parroco', 'PARROCO', [cls.capilla_a])
        cls.feligres = usuario('feligres', 'FELIGRES')

    def payload(self, libro=None, folio='10', partida='5'):
        return {
            'libro': str((libro or self.libro_a).id),
            'numero_folio': folio,
            'numero_partida': partida,
            'fecha_sacramento': '2024-05-01',
            'bautizado': {'nombres': 'NUEVO', 'apellido_paterno': 'BAUTIZADO', 'ci': f'123-{folio}-{partida}', 'sexo': 'M',
                          'reg_civil_oficialia': '178'},
            'padre': {'nombres': 'SOLO NOMBRE'},
            'sacerdote_certificador': {'id': str(self.sacerdote.id)},
            'motivo_edicion': {'tipo': 'ERROR_DIGITACION', 'detalle': 'PRUEBA'},
        }

    def crear(self, **kw):
        self.client.force_authenticate(self.secretario)
        return self.client.post(URL, self.payload(**kw), format='json')

    def test_anonimo_recibe_401(self):
        self.assertEqual(self.client.post(URL, self.payload(), format='json').status_code,
                         status.HTTP_401_UNAUTHORIZED)

    def test_feligres_recibe_403(self):
        self.client.force_authenticate(self.feligres)
        r = self.client.post(URL, self.payload(), format='json')
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_secretario_crea_y_genera_auditoria(self):
        r = self.crear()
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        partida = PartidaBaseModel.objects.get(pk=r.data['partida'])
        self.assertEqual(partida.numero_folio, '10')
        self.assertEqual(partida.bautismo.padre.nombres, 'SOLO NOMBRE')  # padre solo con nombre
        self.assertEqual(partida.bautismo.bautizado.reg_civil_oficialia, '178')
        self.assertEqual(partida.sacerdote_certificador_id, self.sacerdote.id)
        audit = AuditoriaPartidaModel.objects.get(partida=partida)
        self.assertEqual(audit.accion, 'CREACION')
        self.assertEqual(audit.usuario, self.secretario)
        self.assertIsNone(audit.datos_anteriores)
        self.assertEqual(audit.datos_nuevos['numero_partida'], '5')

    def test_bautizado_sin_ci_se_registra(self):
        datos = self.payload()
        del datos['bautizado']['ci']
        self.client.force_authenticate(self.secretario)
        r = self.client.post(URL, datos, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)

    def test_secretario_fuera_de_su_capilla_recibe_403(self):
        r = self.crear(libro=self.libro_b)
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(PartidaBaseModel.objects.exists())

    def test_ubicacion_duplicada_devuelve_400(self):
        self.crear()
        r = self.crear()
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Ya existe una partida', r.data['detail'])
        self.assertEqual(PartidaBaseModel.objects.count(), 1)

    def test_listado_filtrado_por_jurisdiccion(self):
        self.crear()
        partida_b = PartidaBaseModel.objects.create(
            libro=self.libro_b, numero_folio='1', numero_partida='1',
            fecha_sacramento=date(2024, 1, 1), registrado_por=self.parroco)
        r = self.client.get(URL)
        datos = r.data.get('results', r.data) if isinstance(r.data, dict) else r.data
        ids = {str(d['partida']) for d in datos}
        self.assertEqual(len(ids), 1)
        self.assertNotIn(str(partida_b.id), ids)

    def test_listado_filtra_y_pagina_en_servidor(self):
        self.crear(folio='1', partida='1')
        self.crear(folio='2', partida='2')
        otro = self.payload(folio='3', partida='3')
        otro['bautizado'] = {'nombres': 'OTRA', 'apellido_paterno': 'PERSONA', 'ci': '999', 'sexo': 'F'}
        r = self.client.post(URL, otro, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)

        r = self.client.get(URL, {'page_size': 2})
        self.assertEqual((r.data['count'], r.data['total_pages'], len(r.data['results'])), (3, 2, 2))
        r = self.client.get(URL, {'apellido_paterno': 'persona'})
        self.assertEqual(r.data['count'], 1)
        r = self.client.get(URL, {'folio': '2'})
        self.assertEqual([d['partida_detalle']['numero_folio'] for d in r.data['results']], ['2'])

    def test_orden_por_varias_columnas_con_folio_numerico(self):
        for folio, partida in (('2', '1'), ('10', '1'), ('2', '3')):
            self.crear(folio=folio, partida=partida)
        ubic = lambda r: [(d['partida_detalle']['numero_folio'], d['partida_detalle']['numero_partida'])
                          for d in r.data['results']]
        r = self.client.get(URL, {'orden': '-folio,partida'})
        self.assertEqual(ubic(r), [('10', '1'), ('2', '1'), ('2', '3')])  # 10 > 2 (numérico, no texto)
        r = self.client.get(URL, {'orden': 'folio,-partida'})
        self.assertEqual(ubic(r), [('2', '3'), ('2', '1'), ('10', '1')])
        # Búsqueda: orden combinado con un filtro que usa distinct()
        r = self.client.get('/api/sacramentos/busqueda-sacramentos/',
                            {'apellido_paterno': 'BAUTIZADO', 'orden': 'titular,-folio,partida'})
        self.assertEqual([d['numero_folio'] for d in r.data['results']], ['10', '2', '2'])

    def test_anular_deja_anulada_con_auditoria_y_bloquea_edicion(self):
        partida_id = self.crear().data['partida']
        url = f'{URL}{partida_id}/anular/'

        # El secretario no anula (role-permissions.md §4)
        self.assertEqual(self.client.post(url, {'motivo': 'X'}, format='json').status_code,
                         status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.client.post(url, {'motivo': ' '}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)
        r = self.client.post(url, {'motivo': 'ERROR DE DIGITACIÓN'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)
        self.assertEqual(PartidaBaseModel.objects.get(pk=partida_id).estado_partida, 'ANULADA')
        audit = AuditoriaPartidaModel.objects.get(partida_id=partida_id, accion='ANULACION')
        self.assertEqual(audit.motivo_justificacion, 'ERROR DE DIGITACIÓN')
        self.assertEqual(audit.datos_anteriores['estado_partida'], 'ACTIVA')

        r = self.client.put(f'{URL}{partida_id}/', self.payload(), format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.delete(f'{URL}{partida_id}/').status_code,
                         status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(PartidaBaseModel.objects.filter(pk=partida_id).exists())

    def test_reactivar_partida_anulada(self):
        partida_id = self.crear().data['partida']
        url = f'{URL}{partida_id}/reactivar/'
        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.client.post(url, {'motivo': 'X'}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)  # no está anulada
        self.client.post(f'{URL}{partida_id}/anular/', {'motivo': 'ERROR'}, format='json')
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.client.post(url, {'motivo': 'X'}, format='json').status_code,
                         status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.parroco)
        r = self.client.post(url, {'motivo': 'ANULADA POR ERROR'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)
        self.assertEqual(PartidaBaseModel.objects.get(pk=partida_id).estado_partida, 'ACTIVA')
        self.assertTrue(AuditoriaPartidaModel.objects.filter(
            partida_id=partida_id, motivo_justificacion='REACTIVACIÓN: ANULADA POR ERROR').exists())

    def test_editar_registra_modificacion(self):
        partida_id = self.crear().data['partida']
        r = self.client.put(f'{URL}{partida_id}/', self.payload(folio='11'), format='json')
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)
        audit = AuditoriaPartidaModel.objects.get(partida_id=partida_id, accion='MODIFICACION')
        self.assertEqual(audit.datos_anteriores['numero_folio'], '10')
        self.assertEqual(audit.datos_nuevos['numero_folio'], '11')

    def test_bautizado_exige_sexo_pero_no_ci(self):
        self.client.force_authenticate(self.secretario)
        datos = self.payload()
        datos['bautizado'] = {'nombres': 'SOLO', 'apellido_paterno': 'NOMBRE'}
        r = self.client.post(URL, datos, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn('ci', r.data['bautizado'])
        self.assertIn('sexo', r.data['bautizado'])

    def test_editar_sin_cambios_conserva_personas(self):
        partida_id = self.crear().data['partida']
        antes = PartidaBaseModel.objects.get(pk=partida_id).bautismo.bautizado_id
        self.client.put(f'{URL}{partida_id}/', self.payload(), format='json')
        self.assertEqual(PartidaBaseModel.objects.get(pk=partida_id).bautismo.bautizado_id, antes)

    def test_certificado_pdf(self):
        partida_id = self.crear().data['partida']
        r = self.client.get(f'{URL}{partida_id}/certificado/', {'presbitero': str(self.sacerdote.id)})
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r['Content-Type'], 'application/pdf')
        self.assertTrue(r.content.startswith(b'%PDF'))

    def test_secretario_crea_libro_solo_en_su_capilla(self):
        self.client.force_authenticate(self.secretario)
        base = {'tipo_sacramento': 'BAUTISMO', 'numero_libro': '99', 'fecha_apertura': '2024-01-01'}
        r = self.client.post('/api/sacramentos/libros/', {**base, 'capilla': str(self.capilla_b.id)}, format='json')
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)
        r = self.client.post('/api/sacramentos/libros/', {**base, 'capilla': str(self.capilla_a.id)}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        # El secretario no edita ni archiva libros
        r = self.client.patch(f"/api/sacramentos/libros/{r.data['id']}/", {'numero_libro': '98'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_selector_de_libros_filtra_por_jurisdiccion_y_tipo(self):
        self.client.force_authenticate(self.secretario)
        r = self.client.get('/api/sacramentos/libros/', {'tipo_sacramento': 'BAUTISMO', 'all': 'true'})
        self.assertEqual([l['id'] for l in r.data], [str(self.libro_a.id)])
