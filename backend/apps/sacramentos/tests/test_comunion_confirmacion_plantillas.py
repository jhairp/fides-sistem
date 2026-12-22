"""
Primera comunión, confirmación, motivo obligatorio al editar, carnet duplicado, plantillas de
certificado por capilla e impresiones con número de papel membretado. Solo base temporal de tests.
"""
import io
from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import SimpleTestCase
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from rest_framework import status
from rest_framework.test import APITestCase

from apps.sacramentos.adapters.primary.serializers import validar_elementos
from apps.sacramentos.adapters.secondary.certificado_pdf import INTERLINEA, ReportLabCertificadoGenerator
from apps.sacramentos.domain.plantillas_base import elementos_base
from apps.sacramentos.models import (
    AuditoriaPartidaModel,
    CapillaModel,
    ImpresionCertificadoModel,
    LibroSacramentalModel,
    ParroquiaModel,
    PlantillaCertificadoModel,
    PrecioCertificadoModel,
)

User = get_user_model()


def usuario(nombre, rol, capillas=()):
    u = User.objects.create_user(username=nombre, password='x-no-usada')
    u.groups.add(Group.objects.get_or_create(name=rol)[0])
    u.capillas.set(capillas)
    return u


class SacramentosSimplesTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia = ParroquiaModel.objects.create(nombre='PARROQUIA PRUEBA')
        cls.capilla = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA A')
        cls.otra = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA B')
        cls.libros = {
            tipo: LibroSacramentalModel.objects.create(
                capilla=cls.capilla, tipo_sacramento=tipo, numero_libro='1', fecha_apertura=date(2020, 1, 1))
            for tipo in ('COMUNION', 'CONFIRMACION', 'MATRIMONIO', 'BAUTISMO')
        }
        cls.secretario = usuario('secretario', 'SECRETARIO', [cls.capilla])
        cls.parroco = usuario('parroco', 'PARROCO', [cls.capilla])

    def payload(self, tipo, titular, folio='1', partida='1', ci='555'):
        return {
            'libro': str(self.libros[tipo].id), 'numero_folio': folio, 'numero_partida': partida,
            'fecha_sacramento': '2024-06-01',
            titular: {'nombres': 'ANA', 'apellido_paterno': 'PEREZ', 'ci': ci, 'sexo': 'F'},
            'padre': {'nombres': 'JUAN PEREZ'}, 'padrino': {'nombres': 'LUIS'},
            'capilla_bautismo': str(self.otra.id),
        }

    def test_crea_comunion_y_confirmacion_con_parroquia_de_bautismo(self):
        self.client.force_authenticate(self.secretario)
        for ruta, tipo, titular in (('comuniones', 'COMUNION', 'comulgante'),
                                    ('confirmaciones', 'CONFIRMACION', 'confirmado')):
            r = self.client.post(f'/api/sacramentos/{ruta}/', self.payload(tipo, titular), format='json')
            self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
            self.assertEqual(r.data['capilla_bautismo_nombre'], 'CAPILLA B')
            self.assertEqual(r.data[f'{titular}_detalle']['nombres'], 'ANA')
            pdf = self.client.get(f"/api/sacramentos/{ruta}/{r.data['partida']}/certificado/")
            self.assertEqual(pdf.status_code, 200)
            self.assertEqual(pdf['Content-Type'], 'application/pdf')

    def test_carnet_y_ubicacion_duplicados_se_rechazan(self):
        self.client.force_authenticate(self.secretario)
        url = '/api/sacramentos/confirmaciones/'
        self.assertEqual(self.client.post(url, self.payload('CONFIRMACION', 'confirmado'), format='json').status_code, 201)
        r = self.client.post(url, self.payload('CONFIRMACION', 'confirmado', partida='2'), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('carnet', r.data['detail'])
        r = self.client.post(url, self.payload('CONFIRMACION', 'confirmado', ci='777'), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('Ya existe una partida', r.data['detail'])

    def test_editar_exige_motivo_y_lo_audita(self):
        self.client.force_authenticate(self.secretario)
        url = '/api/sacramentos/comuniones/'
        partida = self.client.post(url, self.payload('COMUNION', 'comulgante'), format='json').data['partida']
        datos = self.payload('COMUNION', 'comulgante', folio='2')
        self.assertEqual(self.client.put(f'{url}{partida}/', datos, format='json').status_code, 400)
        datos['motivo_edicion'] = {'tipo': 'ACTUALIZACION', 'detalle': 'SE AGREGÓ NOTA'}
        r = self.client.put(f'{url}{partida}/', datos, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        audit = AuditoriaPartidaModel.objects.get(partida_id=partida, accion='MODIFICACION')
        self.assertEqual(audit.tipo_motivo, 'ACTUALIZACION')
        self.assertIn('SE AGREGÓ NOTA', audit.motivo_justificacion)

    def test_matrimonio_con_padres_y_parroquia_de_bautismo(self):
        self.client.force_authenticate(self.secretario)
        rapida = self.client.post('/api/sacramentos/capillas/registro_rapido/', {'nombre': 'achiri'}, format='json')
        self.assertEqual(rapida.status_code, 201)
        self.assertTrue(CapillaModel.objects.get(pk=rapida.data['id']).registro_minimo)
        # Repetir el nombre devuelve la misma capilla
        self.assertEqual(self.client.post('/api/sacramentos/capillas/registro_rapido/', {'nombre': 'ACHIRI'},
                                          format='json').data['id'], rapida.data['id'])
        contrayente = {'apellido_paterno': 'P', 'fecha_nacimiento': '1990-01-01'}
        r = self.client.post('/api/sacramentos/matrimonios/', {
            'libro': str(self.libros['MATRIMONIO'].id), 'numero_folio': '1', 'numero_partida': '1',
            'fecha_sacramento': '2024-06-01',
            'novio': {**contrayente, 'nombres': 'CIRILO', 'ci': '1'},
            'novia': {**contrayente, 'nombres': 'CRISTINA', 'ci': '1'},
        }, format='json')
        self.assertEqual(r.status_code, 400)  # mismo carnet en novio y novia
        r = self.client.post('/api/sacramentos/matrimonios/', {
            'libro': str(self.libros['MATRIMONIO'].id), 'numero_folio': '1', 'numero_partida': '1',
            'fecha_sacramento': '2024-06-01',
            'novio': {**contrayente, 'nombres': 'CIRILO', 'ci': '1'},
            'novia': {**contrayente, 'nombres': 'CRISTINA', 'ci': '2'},
            'padre_novio': {'nombres': 'JORGE MENDOZA'}, 'madre_novia': {'nombres': 'CARMEN ARCE'},
            'capilla_bautismo_novio': rapida.data['id'], 'reg_civil_lugar': 'LA PAZ',
        }, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['capilla_bautismo_novio_nombre'], 'ACHIRI')
        self.assertEqual(r.data['padre_novio_detalle']['nombres'], 'JORGE MENDOZA')
        pdf = self.client.get(f"/api/sacramentos/matrimonios/{r.data['partida']}/certificado/")
        self.assertEqual(pdf.status_code, 200)

    def test_libro_duplicado_mensaje_claro(self):
        self.client.force_authenticate(self.secretario)
        r = self.client.post('/api/sacramentos/libros/', {
            'capilla': str(self.capilla.id), 'tipo_sacramento': 'COMUNION', 'numero_libro': '1',
            'fecha_apertura': '2024-01-01'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('numero_libro', r.data)


class PlantillasEImpresionesTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia = ParroquiaModel.objects.create(nombre='PARROQUIA PRUEBA')
        cls.capilla = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA A')
        cls.otra = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA B')
        cls.libro = LibroSacramentalModel.objects.create(
            capilla=cls.capilla, tipo_sacramento='BAUTISMO', numero_libro='1', fecha_apertura=date(2020, 1, 1))
        cls.secretario = usuario('secretario', 'SECRETARIO', [cls.capilla])
        cls.parroco = usuario('parroco', 'PARROCO', [cls.capilla])
        cls.base = PlantillaCertificadoModel.objects.get(es_base=True, tipo_sacramento='BAUTISMO')

    def crear_bautismo(self):
        self.client.force_authenticate(self.secretario)
        return self.client.post('/api/sacramentos/bautismos/', {
            'libro': str(self.libro.id), 'numero_folio': '1', 'numero_partida': '1', 'fecha_sacramento': '2024-01-01',
            'bautizado': {'nombres': 'ANA', 'apellido_paterno': 'P', 'sexo': 'F'},
        }, format='json').data['partida']

    def test_plantilla_base_existe_y_no_se_edita(self):
        self.client.force_authenticate(self.parroco)
        r = self.client.patch(f'/api/sacramentos/plantillas-certificado/{self.base.id}/', {'nombre': 'X'}, format='json')
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.client.delete(f'/api/sacramentos/plantillas-certificado/{self.base.id}/').status_code, 403)

    def test_hay_una_base_por_sacramento_con_su_lienzo(self):
        for tipo in ('BAUTISMO', 'MATRIMONIO', 'COMUNION', 'CONFIRMACION'):
            base = PlantillaCertificadoModel.objects.get(es_base=True, tipo_sacramento=tipo)
            self.assertTrue(any(e['tipo'] == 'campo' for e in base.elementos), tipo)
        self.client.force_authenticate(self.secretario)
        campos = self.client.get('/api/sacramentos/plantillas-certificado/campos/').data
        self.assertIn('novia', [c['clave'] for c in campos['MATRIMONIO']])
        self.assertTrue(all(c['ejemplo'] for c in campos['CONFIRMACION'] if c['clave'] == 'titular'))

    def test_crear_con_capillas_las_quita_de_la_base_y_vista_previa(self):
        elementos = [
            {'tipo': 'texto', 'x': 20, 'y': 30, 'texto': 'CERTIFICADO', 'tamano': 18, 'negrita': True},
            {'tipo': 'campo', 'x': 20, 'y': 50, 'campo': 'titular', 'etiqueta': 'Nombre:', 'ancho': 150},
            {'tipo': 'linea', 'x': 20, 'y': 60, 'ancho': 150, 'punteada': True, 'imprimir': False},
        ]
        nueva = {'nombre': 'SANTUARIO', 'tipo_sacramento': 'CONFIRMACION', 'elementos': elementos}
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.client.post('/api/sacramentos/plantillas-certificado/', nueva, format='json').status_code, 403)
        self.client.force_authenticate(self.parroco)
        # Solo capillas de su jurisdicción
        r = self.client.post('/api/sacramentos/plantillas-certificado/', {**nueva, 'capillas_ids': [str(self.otra.id)]},
                             format='json')
        self.assertEqual(r.status_code, 403)
        # Un campo que no es del sacramento se rechaza
        malo = {**nueva, 'elementos': [{'tipo': 'campo', 'x': 1, 'y': 1, 'campo': 'novia'}]}
        self.assertEqual(self.client.post('/api/sacramentos/plantillas-certificado/', malo, format='json').status_code, 400)
        r = self.client.post('/api/sacramentos/plantillas-certificado/', {**nueva, 'capillas_ids': [str(self.capilla.id)]},
                             format='json')
        self.assertEqual(r.status_code, 201, r.data)
        pid = r.data['id']
        self.assertEqual([c['nombre'] for c in r.data['capillas']], ['CAPILLA A'])
        self.capilla.refresh_from_db()
        self.assertEqual(str(self.capilla.plantilla_confirmacion_id), pid)
        self.assertIsNone(self.capilla.plantilla_bautismo_id)  # los demás sacramentos siguen con su base
        base_conf = self.client.get('/api/sacramentos/plantillas-certificado/').data
        base_conf = next(p for p in base_conf if p['es_base'] and p['tipo_sacramento'] == 'CONFIRMACION')
        self.assertNotIn('CAPILLA A', [c['nombre'] for c in base_conf['capillas']])
        for guias in ('0', '1'):
            pdf = self.client.get(f'/api/sacramentos/plantillas-certificado/{pid}/vista_previa/', {'guias': guias})
            self.assertEqual(pdf.status_code, 200)
            self.assertTrue(pdf.content.startswith(b'%PDF'))
        # Vista previa sin guardar (el secretario también puede)
        self.client.force_authenticate(self.secretario)
        pdf = self.client.post('/api/sacramentos/plantillas-certificado/vista_previa_borrador/',
                               {'tipo_sacramento': 'MATRIMONIO', 'elementos': elementos[:1]}, format='json')
        self.assertEqual(pdf.status_code, 200)
        self.client.force_authenticate(self.parroco)
        # Quitar la capilla de la plantilla la devuelve a la base
        r = self.client.patch(f'/api/sacramentos/plantillas-certificado/{pid}/', {'capillas_ids': []}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.capilla.refresh_from_db()
        self.assertIsNone(self.capilla.plantilla_confirmacion_id)
        # Dar de baja la plantilla también devuelve sus capillas a la base
        self.client.patch(f'/api/sacramentos/plantillas-certificado/{pid}/', {'capillas_ids': [str(self.capilla.id)]},
                          format='json')
        self.client.delete(f'/api/sacramentos/plantillas-certificado/{pid}/')
        self.capilla.refresh_from_db()
        self.assertIsNone(self.capilla.plantilla_confirmacion_id)

    def test_registrar_impresion_con_numero_unico(self):
        partida = self.crear_bautismo()
        url = f'/api/sacramentos/bautismos/{partida}/impresiones/'
        PrecioCertificadoModel.objects.create(capilla=self.capilla, tipo_sacramento='BAUTISMO', precio=0)  # gratuito
        r = self.client.post(url, {'numero_papel': ' 171764 '}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['numero_papel'], '171764')
        self.assertEqual(r.data['plantilla_nombre'], 'BASE BAUTISMO')
        self.assertEqual(self.client.post(url, {'numero_papel': '171764'}, format='json').status_code, 400)
        self.assertEqual(len(self.client.get(url).data), 1)
        self.assertEqual(ImpresionCertificadoModel.objects.count(), 1)
        # Fuera de jurisdicción: 404
        self.client.force_authenticate(usuario('otro', 'SECRETARIO', [self.otra]))
        self.assertEqual(self.client.post(url, {'numero_papel': '1'}, format='json').status_code, 404)


class NotasMarginalesEnSuEspacioTests(SimpleTestCase):
    """Una nota marginal larga reduce su letra en vez de imprimirse encima de lo que sigue."""

    SIGUIENTE = {'BAUTISMO': lambda e: str(e.get('texto', '')).startswith('Los datos que anteceden'),
                 'MATRIMONIO': lambda e: e.get('campo') == 'lugar_fecha_emision'}

    def imprimir(self, tipo, nota):
        """(tamaño con que se dibuja la nota, líneas a ese tamaño, líneas a tamaño normal, elemento)"""
        elementos = elementos_base(tipo)
        notas = next(e for e in elementos if e.get('campo') == 'notas')
        with patch.object(ReportLabCertificadoGenerator, '_texto') as dibujar:
            ReportLabCertificadoGenerator().generar_certificado_pdf({'elementos': [notas], 'valores': {'notas': nota}})
        _, _, _, ancho, tam, etiqueta, fuente_et, valor, fuente, _ = dibujar.call_args.args
        c = canvas.Canvas(io.BytesIO())
        lineas = [len(ReportLabCertificadoGenerator._lineas(c, ancho, t, f'{etiqueta} ', fuente_et, valor, fuente))
                  for t in (tam, notas['tamano'])]
        return tam, lineas[0], lineas[1], notas, next(e for e in elementos if self.SIGUIENTE[tipo](e))

    def test_nota_de_cuatro_lineas_cabe_antes_de_lo_que_sigue(self):
        for tipo in ('BAUTISMO', 'MATRIMONIO'):
            nota = 'NOTA FICTICIA'
            while self.imprimir(tipo, nota)[2] < 4:
                nota += ' NOTA FICTICIA'
            tam, lineas, _, notas, siguiente = self.imprimir(tipo, nota)
            self.assertLess(tam, notas['tamano'], tipo)
            self.assertGreaterEqual(tam, 6, tipo)
            self.assertLessEqual(lineas * tam * INTERLINEA, notas['alto'] * mm, tipo)
            self.assertLess(notas['y'] + notas['alto'], siguiente['y'], tipo)

    def test_nota_corta_conserva_su_tamano_y_la_letra_no_baja_de_seis(self):
        self.assertEqual(self.imprimir('BAUTISMO', 'NINGUNA')[0], 11)
        self.assertEqual(self.imprimir('BAUTISMO', 'NOTA FICTICIA ' * 200)[0], 6)

    def test_el_editor_conserva_el_alto_maximo(self):
        self.assertEqual(next(e for e in validar_elementos(elementos_base('BAUTISMO')) if e.get('campo') == 'notas')['alto'], 8.2)
