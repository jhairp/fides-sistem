"""Capacidad de los libros, lugares vacíos y propuesta de capacidad."""
from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import SimpleTestCase
from rest_framework.test import APITestCase

from apps.sacramentos.domain.ocupacion_libro import pagina_de, sugerir_capacidad
from apps.sacramentos.models import (
    AuditoriaCambioModel, CapillaModel, LibroSacramentalModel, ParroquiaModel, PartidaBaseModel,
)

URL = '/api/sacramentos/libros/'
User = get_user_model()


class ReglaDeCapacidadTests(SimpleTestCase):
    def test_pagina_de_un_folio(self):
        casos = {'89': 89, '89A': 89, ' 7 ': 7, '10-BIS': 10, 'A1': None, '': None, '12345678': None}
        for folio, pagina in casos.items():
            self.assertEqual(pagina_de(folio), pagina, folio)

    def test_propone_200_paginas_aunque_haya_un_folio_mal_escrito(self):
        filas = [(str(p), str(p * 3 - i)) for p in range(1, 201) for i in range(3)] + [('1986', '5')]
        self.assertEqual(sugerir_capacidad(filas, 400, 3), {'paginas': 200, 'partidas_por_pagina': 3})
        self.assertIsNone(sugerir_capacidad(filas, 200, 3))

    def test_propone_dos_por_pagina_segun_la_numeracion(self):
        filas = [(str(p), str(p * 2)) for p in range(1, 400, 9)]
        self.assertEqual(sugerir_capacidad(filas, 400, 3), {'paginas': 400, 'partidas_por_pagina': 2})

    def test_sin_propuesta(self):
        self.assertIsNone(sugerir_capacidad([('200', '600')], 400, 3))  # muy pocos registros
        self.assertIsNone(sugerir_capacidad([(str(p), str(p * 3)) for p in range(1, 401)], 400, 3))


class OcupacionLibrosTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia = ParroquiaModel.objects.create(nombre='PARROQUIA PRUEBA')
        cls.capilla = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA A')
        otra = CapillaModel.objects.create(parroquia=parroquia, nombre='CAPILLA B')

        def usuario(nombre, rol, capillas=()):
            u = User.objects.create_user(username=nombre, password='x-no-usada')
            u.groups.add(Group.objects.get_or_create(name=rol)[0])
            u.capillas.set(capillas)
            return u

        cls.parroco = usuario('parroco', 'PARROCO', [cls.capilla])
        cls.secretario = usuario('secretario', 'SECRETARIO', [cls.capilla])
        cls.ajeno = usuario('ajeno', 'PARROCO', [otra])
        cls.feligres = usuario('feligres', 'FELIGRES')
        cls.libro = LibroSacramentalModel.objects.create(
            capilla=cls.capilla, tipo_sacramento='BAUTISMO', numero_libro='1', fecha_apertura=date(2020, 1, 1))
        # Página 1 llena y con una de más, página 2 con una anulada, página 900 fuera del libro
        for folio, partida, estado in [('1', '1', 'ACTIVA'), ('1', '2', 'ACTIVA'), ('1', 'REPOS', 'ACTIVA'),
                                       ('1A', '3', 'ACTIVA'), ('2', '4', 'ANULADA'), ('900', '5', 'ACTIVA')]:
            PartidaBaseModel.objects.create(
                libro=cls.libro, numero_folio=folio, numero_partida=partida, estado_partida=estado,
                fecha_sacramento=date(2020, 1, 1), registrado_por=cls.parroco)

    def listar(self, **params):
        self.client.force_authenticate(self.parroco)
        return self.client.get(URL, {'all': 'true', **params}).data

    def test_base_y_lugares_vacios(self):
        libro = self.listar(ocupacion='true')[0]
        self.assertEqual((libro['paginas'], libro['partidas_por_pagina'], libro['total_partidas']), (400, 3, 6))
        self.assertEqual(libro['lugares_vacios'], 1200 - 4)
        self.assertIsNone(self.listar()[0]['lugares_vacios'])

    def test_ajustar_la_capacidad_completa_el_libro_y_queda_en_auditoria(self):
        self.client.force_authenticate(self.parroco)
        antes = AuditoriaCambioModel.objects.count()
        r = self.client.patch(f'{URL}{self.libro.id}/', {'paginas': 2, 'partidas_por_pagina': 1}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(self.listar(ocupacion='true')[0]['lugares_vacios'], 0)
        self.assertEqual(AuditoriaCambioModel.objects.count(), antes + 1)

    def test_capacidad_invalida(self):
        self.client.force_authenticate(self.parroco)
        for datos in ({'paginas': 0}, {'paginas': 5000}, {'partidas_por_pagina': 0}, {'paginas': ''}):
            self.assertEqual(self.client.patch(f'{URL}{self.libro.id}/', datos, format='json').status_code, 400, datos)

    def test_paginas_del_libro(self):
        self.client.force_authenticate(self.secretario)
        r = self.client.get(f'{URL}{self.libro.id}/paginas/')
        self.assertEqual([(p['pagina'], len(p['partidas'])) for p in r.data['registros']], [(1, 4), (2, 1)])
        self.assertEqual(r.data['fuera'], [{'folio': '900', 'partida': '5'}])
        self.assertEqual(r.data['libro']['lugares_vacios'], 1196)

    def test_permisos(self):
        ruta = f'{URL}{self.libro.id}/'
        self.assertEqual(self.client.get(f'{ruta}paginas/').status_code, 401)
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.client.patch(ruta, {'paginas': 200}, format='json').status_code, 403)
        for usuario in (self.ajeno, self.feligres):
            self.client.force_authenticate(usuario)
            self.assertEqual(self.client.get(f'{ruta}paginas/').status_code, 404)
            self.assertEqual(self.client.get(f'{URL}sugerencias/').data, [])

    def test_sugerencias(self):
        PartidaBaseModel.objects.bulk_create(
            PartidaBaseModel(libro=self.libro, numero_folio=str(p), numero_partida=str(p * 3 + 100),
                             fecha_sacramento=date(2020, 1, 1), registrado_por=self.parroco) for p in range(3, 201))
        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.client.get(f'{URL}sugerencias/').data,
                         [{'id': str(self.libro.id), 'paginas': 200, 'partidas_por_pagina': 3}])
