"""Búsqueda de sacramentos entre iglesias: alcance y campos visibles por jurisdicción. Base temporal de tests."""
from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from apps.sacramentos.models import (
    CapillaModel, LibroSacramentalModel, ParroquiaModel, PartidaBaseModel, PartidaBautismoModel,
    PartidaMatrimonioModel, PersonaModel,
)

URL = '/api/sacramentos/busqueda-sacramentos/'
User = get_user_model()

CAMPOS_RESTRINGIDOS = {
    'id', 'partida_id', 'tipo_sacramento', 'numero_libro', 'numero_folio', 'numero_partida',
    'fecha_sacramento', 'titular_principal', 'titular_secundario', 'titular_fecha_nacimiento', 'titular_secundario_fecha_nacimiento',
    'capilla_nombre', 'acceso_restringido',
}


def usuario(nombre, rol, capilla=None):
    u = User.objects.create_user(username=nombre, password='x-no-usada')
    u.groups.add(Group.objects.get_or_create(name=rol)[0])
    if capilla:
        u.capillas.add(capilla)
    return u


class BusquedaEntreIglesiasTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia_1 = ParroquiaModel.objects.create(nombre='PARROQUIA UNO')
        parroquia_2 = ParroquiaModel.objects.create(nombre='PARROQUIA DOS')
        cls.propia = CapillaModel.objects.create(parroquia=parroquia_1, nombre='CAPILLA PROPIA')
        cls.ajena = CapillaModel.objects.create(parroquia=parroquia_2, nombre='CAPILLA AJENA')
        cls.secretario = usuario('secretario', 'SECRETARIO', cls.propia)
        cls.admin = usuario('admin', 'ADMINISTRADOR')
        cls.feligres = usuario('feligres', 'FELIGRES')

        sacerdote = PersonaModel.objects.create(nombres='P. CELEBRANTE', apellido_paterno='X',
                                                tipo_persona='SACERDOTE')

        def bautismo(capilla, nombre, ci):
            libro = LibroSacramentalModel.objects.create(
                capilla=capilla, tipo_sacramento='BAUTISMO', numero_libro='7', fecha_apertura=date(2000, 1, 1))
            partida = PartidaBaseModel.objects.create(
                libro=libro, numero_folio='12', numero_partida='3', fecha_sacramento=date(2001, 2, 3),
                sacerdote_celebrante=sacerdote, observaciones='NOTA PRIVADA', registrado_por=cls.secretario)
            PartidaBautismoModel.objects.create(
                partida=partida,
                bautizado=PersonaModel.objects.create(nombres=nombre, apellido_paterno='BUSCADO', ci=ci,
                                                      fecha_nacimiento=date(2000, 5, 6)),
                padre=PersonaModel.objects.create(nombres='PADRE', apellido_paterno='BUSCADO'),
            )
            return partida

        cls.partida_propia = bautismo(cls.propia, 'PROPIO', '111')
        cls.partida_ajena = bautismo(cls.ajena, 'AJENO', '222')

        libro_m = LibroSacramentalModel.objects.create(
            capilla=cls.ajena, tipo_sacramento='MATRIMONIO', numero_libro='2', fecha_apertura=date(2000, 1, 1))
        cls.matrimonio_ajeno = PartidaBaseModel.objects.create(
            libro=libro_m, numero_folio='4', numero_partida='9', fecha_sacramento=date(2020, 1, 1),
            registrado_por=cls.secretario)
        PartidaMatrimonioModel.objects.create(
            partida=cls.matrimonio_ajeno,
            novio=PersonaModel.objects.create(nombres='NOVIO', apellido_paterno='CASADO', ci='333',
                                              fecha_nacimiento=date(1990, 1, 1)),
            novia=PersonaModel.objects.create(nombres='NOVIA', apellido_paterno='CASADA', ci='444',
                                              fecha_nacimiento=date(1992, 2, 2)),
        )

    def resultados(self, **params):
        r = self.client.get(URL, params)
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)
        return {d['id']: d for d in r.data['results']}

    def test_secretario_encuentra_partidas_de_todas_las_iglesias(self):
        self.client.force_authenticate(self.secretario)
        res = self.resultados(apellido_paterno='BUSCADO')
        self.assertEqual(set(res), {str(self.partida_propia.id), str(self.partida_ajena.id)})

    def test_partida_ajena_solo_muestra_datos_de_localizacion(self):
        self.client.force_authenticate(self.secretario)
        ajena = self.resultados(apellido_paterno='BUSCADO')[str(self.partida_ajena.id)]
        self.assertEqual(set(ajena), CAMPOS_RESTRINGIDOS)
        self.assertTrue(ajena['acceso_restringido'])
        self.assertEqual(
            (ajena['numero_libro'], ajena['numero_folio'], ajena['numero_partida'], ajena['capilla_nombre'],
             ajena['fecha_sacramento'], ajena['titular_fecha_nacimiento']),
            ('7', '12', '3', 'CAPILLA AJENA', '2001-02-03', '2000-05-06'))
        self.assertIn('AJENO', ajena['titular_principal'])
        self.assertNotIn('222', str(ajena))
        self.assertNotIn('NOTA PRIVADA', str(ajena))

    def test_partida_propia_se_ve_completa(self):
        self.client.force_authenticate(self.secretario)
        propia = self.resultados(apellido_paterno='BUSCADO')[str(self.partida_propia.id)]
        self.assertFalse(propia['acceso_restringido'])
        self.assertIn('PROPIO', propia['titular_principal'])
        self.assertEqual((propia['titular_ci'], propia['observaciones']), ('111', 'NOTA PRIVADA'))

    def test_detalle_de_partida_ajena_tambien_se_recorta(self):
        self.client.force_authenticate(self.secretario)
        r = self.client.get(f'{URL}{self.partida_ajena.id}/')
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(set(r.data), CAMPOS_RESTRINGIDOS)
        self.assertNotIn('detalles_adicionales', r.data)

        r = self.client.get(f'{URL}{self.matrimonio_ajeno.id}/')
        self.assertEqual(set(r.data), CAMPOS_RESTRINGIDOS)
        self.assertEqual((r.data['titular_fecha_nacimiento'], r.data['titular_secundario_fecha_nacimiento']),
                         ('1990-01-01', '1992-02-02'))
        self.assertEqual((r.data['titular_principal'], r.data['titular_secundario']),
                         ('NOVIO CASADO', 'NOVIA CASADA'))
        self.assertNotIn('333', str(r.data))
        self.assertNotIn('444', str(r.data))

        r = self.client.get(f'{URL}{self.partida_propia.id}/')
        self.assertEqual(r.data['detalles_adicionales']['padre'], 'PADRE BUSCADO')

    def test_administrador_ve_todo_completo(self):
        self.client.force_authenticate(self.admin)
        res = self.resultados(apellido_paterno='BUSCADO')
        self.assertEqual(len(res), 2)
        self.assertTrue(all(not d['acceso_restringido'] and 'titular_ci' in d for d in res.values()))

    def test_feligres_y_anonimo_no_acceden(self):
        self.assertEqual(self.client.get(URL).status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.feligres)
        self.assertEqual(self.client.get(URL).status_code, status.HTTP_403_FORBIDDEN)
