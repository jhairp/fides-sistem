import tempfile
from io import StringIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from apps.sacramentos.domain.importacion_trinidad import (
    buscar_sacerdote, leer_tablas, limpiar, nombre_sacerdote, numero_libro, separar_apellidos, separar_nombre,
)
from apps.sacramentos.models import (
    CapillaModel, LibroSacramentalModel, PartidaBaseModel, PartidaBautismoModel, PartidaMatrimonioModel, PersonaModel,
)

BAUTISMO = dict(
    id=1, baptism_book='5', baptism_page='10', baptism_item='20', baptism_date='1950-05-01', god_parent_one='LUIS ROJAS',
    god_parent_two='--', god_parent_three='', certificate_officialdom='123', certificate_book='4/50',
    certificate_item='SIN DATOS', parish_priest='P. FRANCISCO KREKEL', observation='NINGUNA', voided=0,
    voided_justification='', row_old=0, person_id=1)
PERSONA = dict(id=1, first_name='JUAN', last_name='DE LA CRUZ MAMANI', gender='Masculino', birth_date='1950-04-01',
               birth_country='LA PAZ', father='PEDRO DE LA CRUZ', mather='ANA MARIA MAMANI')
MATRIMONIO = dict(
    id=1, marriage_book='1', marriage_page='2', marriage_item='3', marriage_date='1990-01-01',
    information_witnesses_one='A UNO', information_witnesses_two='B DOS', presence_witnesses_one='C TRES',
    presence_witnesses_two='-', certificate_officialdom='-', certificate_book='-', certificate_item='-',
    certificate_folder='-', parish_priest='', observation='', voided=0, voided_justification='', row_old=0,
    man_person_id=90, woman_person_id=91, man_baptism_book='7', man_baptism_page='8', man_baptism_item='9',
    woman_baptism_book='', woman_baptism_page='', woman_baptism_item='')


def insert(tabla, filas):
    def valor(v):
        return 'NULL' if v is None else str(v) if isinstance(v, int) else "'" + v.replace("'", "''") + "'"
    columnas = ', '.join(f'`{c}`' for c in filas[0])
    return f'INSERT INTO `{tabla}` ({columnas}) VALUES\n' + ',\n'.join(
        '(' + ', '.join(valor(v) for v in f.values()) + ')' for f in filas) + ';\n'


class ReglasTests(SimpleTestCase):
    def test_lee_insert_con_comillas_nulos_y_escapes(self):
        sql = "INSERT INTO `t` (`a`, `b`, `c`) VALUES\n(1, 'D''A (x), \\'y\\'', NULL),\n(2, '', '3');\n"
        self.assertEqual(leer_tablas(sql, ['t'])['t'],
                         [{'a': '1', 'b': "D'A (x), 'y'", 'c': None}, {'a': '2', 'b': '', 'c': '3'}])

    def test_limpieza(self):
        self.assertIsNone(limpiar('-- --'))
        self.assertIsNone(limpiar('sin datos'))
        self.assertEqual([numero_libro(x) for x in ('18.0', '84|', '1 A', '')], ['18', '84', '1A', None])
        self.assertEqual(separar_apellidos('DE LA CRUZ MAMANI'), ('DE LA CRUZ', 'MAMANI'))
        self.assertEqual(separar_nombre('ANA MARIA MAMANI', ('MAMANI',)), ('ANA MARIA', 'MAMANI', None))
        self.assertEqual(separar_nombre('ANA MAMANI QUISPE', ('MAMANI',)), ('ANA', 'MAMANI', 'QUISPE'))

    def test_sacerdotes(self):
        self.assertEqual(nombre_sacerdote('P. SANTIAGO KAYL C.S.S.R.'), 'SANTIAGO KAYL')
        self.assertIsNone(nombre_sacerdote('RECTIFICACION SEGUN RESOLUCION N 1/02'))
        conocidos = {'FRANCISCO KREKEL': 1, 'MARCELO RAMIREZ SIMON': 1}
        self.assertEqual(buscar_sacerdote('FRANCISCO FREKEL', conocidos), ('FRANCISCO KREKEL', 'TIPEO'))
        self.assertEqual(buscar_sacerdote('BERNARDO KREKEL', conocidos), (None, None))
        self.assertEqual(buscar_sacerdote('MARCELO RAMIREZ', conocidos)[1], 'POSIBLE')


class ImportarTrinidadTests(TestCase):
    def setUp(self):
        get_user_model().objects.create_superuser('admin', password='x')
        self.capilla = CapillaModel.objects.create(nombre='SANTÍSIMA TRINIDAD')
        self.krekel = PersonaModel.objects.create(nombres='FRANCISCO', apellido_paterno='KREKEL', tipo_persona='SACERDOTE')

    def importar(self, bautismos, personas, matrimonios=(), **opciones):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / 'b.sql'
            ruta.write_text(insert('persons', personas) + insert('baptisms', bautismos)
                            + (insert('marriages', matrimonios) if matrimonios else ''), encoding='utf-8')
            call_command('importar_trinidad', archivo=str(ruta), capilla='santisima trinidad', stdout=StringIO(), **opciones)
            return (Path(carpeta) / 'trinidad_apartadas.csv').read_text(encoding='utf-8-sig')

    def test_une_copias_usa_sacerdote_registrado_y_es_idempotente(self):
        copia = {**BAUTISMO, 'id': 2, 'person_id': 2, 'baptism_book': '5.0', 'observation': 'CONTRAJO MATRIMONIO',
                 'parish_priest': 'P. FRANCISCO FREKEL'}
        for _ in range(2):
            self.importar([BAUTISMO, copia], [PERSONA, {**PERSONA, 'id': 2}])
        b = PartidaBautismoModel.objects.get()
        self.assertEqual(b.partida.observaciones, 'CONTRAJO MATRIMONIO')
        self.assertEqual(b.partida.sacerdote_celebrante, self.krekel)
        self.assertEqual((b.bautizado.apellido_paterno, b.bautizado.apellido_materno), ('DE LA CRUZ', 'MAMANI'))
        self.assertIsNone(b.bautizado.sexo)
        self.assertEqual((b.bautizado.reg_civil_libro, b.bautizado.reg_civil_partida), ('4/50', None))
        self.assertEqual((b.padre.apellido_paterno, b.madre.nombres), ('DE LA CRUZ', 'ANA MARIA'))
        self.assertIsNone(b.madrina)
        self.assertEqual(LibroSacramentalModel.objects.get().numero_libro, '5')
        self.assertEqual(PersonaModel.objects.filter(tipo_persona='SACERDOTE').count(), 1)

    def test_variante_revisada_va_al_sacerdote_completo(self):
        completo = PersonaModel.objects.create(nombres='PABLO', apellido_paterno='AGRAMONT', apellido_materno='SANGA',
                                               tipo_persona='SACERDOTE')
        PersonaModel.objects.create(nombres='PABLO', apellido_paterno='AGRAMONT', tipo_persona='SACERDOTE')
        self.importar([{**BAUTISMO, 'parish_priest': 'DIAC. PABLO AGRAMON'}], [PERSONA])
        self.assertEqual(PartidaBaseModel.objects.get().sacerdote_celebrante, completo)

    def test_aparta_conflictos_y_fecha_de_relleno(self):
        otra = {**PERSONA, 'id': 2, 'first_name': 'ROSA'}
        apartadas = self.importar(
            [BAUTISMO, {**BAUTISMO, 'id': 2, 'person_id': 2},
             {**BAUTISMO, 'id': 3, 'baptism_book': '74', 'baptism_date': '2024-10-10'},
             {**BAUTISMO, 'id': 4, 'baptism_page': ''}], [PERSONA, otra])
        self.assertFalse(PartidaBaseModel.objects.exists())
        self.assertEqual(len(apartadas.strip().splitlines()), 5)

    def test_libro_18_corrige_el_anio_y_lo_marca(self):
        self.importar([{**BAUTISMO, 'baptism_book': '18.0', 'baptism_date': '1974-11-03'}], [PERSONA])
        p = PartidaBaseModel.objects.get()
        self.assertEqual(p.fecha_sacramento.isoformat(), '1954-11-03')
        self.assertIn('REVISAR: EL ORIGEN DICE 1974-11-03', p.nota_interna)

    def test_matrimonio(self):
        self.importar([BAUTISMO], [PERSONA, {**PERSONA, 'id': 90}, {**PERSONA, 'id': 91, 'first_name': 'EVA'}], [MATRIMONIO])
        m = PartidaMatrimonioModel.objects.get()
        self.assertEqual((m.novio.sexo, m.novia.sexo, m.testigo_2), ('M', 'F', None))
        self.assertEqual(m.partida.nota_interna,
                         'TESTIGOS DE INFORMACIÓN: A UNO Y B DOS\nBAUTISMO NOVIO: LIBRO 7, FOLIO 8, PARTIDA 9')

    def test_no_pisa_partidas_existentes_ni_guarda_al_simular(self):
        self.importar([BAUTISMO], [PERSONA], simular=True)
        self.assertFalse(PartidaBaseModel.objects.exists())
        libro = LibroSacramentalModel.objects.create(capilla=self.capilla, tipo_sacramento='BAUTISMO', numero_libro='5',
                                                     fecha_apertura='1950-01-01')
        PartidaBaseModel.objects.create(libro=libro, numero_folio='10', numero_partida='20', fecha_sacramento='1950-05-01',
                                        registrado_por=get_user_model().objects.get())
        self.assertIn('ASIENTO YA REGISTRADO', self.importar([BAUTISMO], [PERSONA]))
        self.assertEqual(PartidaBaseModel.objects.count(), 1)
