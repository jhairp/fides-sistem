"""Catálogo de tipos de evento y su oferta por capilla: permisos, baja lógica, unicidad, datos iniciales y migración."""
from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.migrations.executor import MigrationExecutor
from django.db import connection
from django.test import TransactionTestCase
from rest_framework import status
from rest_framework.test import APITestCase

from apps.liturgia.models import TipoEventoCapillaModel, TipoEventoModel
from apps.liturgia.tests.utils import catalogo, oferta
from apps.sacramentos.models import CapillaModel, ParroquiaModel

URL_TIPOS = '/api/liturgia/tipos-evento/'
URL_OFERTAS = '/api/liturgia/tipos-evento-capilla/'
User = get_user_model()
migracion_precios = import_module('apps.liturgia.migrations.0019_precios_por_capilla')


def usuario(nombre, rol, capilla=None):
    u = User.objects.create_user(username=nombre, password='x-no-usada')
    u.groups.add(Group.objects.get_or_create(name=rol)[0])
    if capilla:
        u.capillas.add(capilla)
    return u


class TiposEventoTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        parroquia = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        cls.parroquia = parroquia
        cls.gran_poder = CapillaModel.objects.create(nombre='SANTUARIO "JESÚS DEL GRAN PODER"', parroquia=parroquia)
        cls.rita = CapillaModel.objects.create(nombre='SANTA RITA', parroquia=parroquia)
        catalogo()
        cls.admin = usuario('admin', 'ADMINISTRADOR')
        cls.parroco = usuario('parroco', 'PARROCO', cls.rita)
        cls.rector = usuario('rector', 'RECTOR', cls.rita)
        cls.secretario = usuario('secretario', 'SECRETARIO', cls.rita)
        cls.feligres = usuario('feligres', 'FELIGRES')

    def test_catalogo_inicial_y_prestes_solo_en_gran_poder(self):
        self.assertEqual(TipoEventoModel.objects.filter(es_comun=True).count(), 10)
        prestes = TipoEventoModel.objects.get(codigo='MISA_PRESTES_MAYORES')
        self.assertFalse(prestes.es_comun)
        self.assertEqual(list(prestes.capillas.values_list('capilla__nombre', flat=True)), [self.gran_poder.nombre])
        self.assertEqual(TipoEventoCapillaModel.objects.filter(capilla=self.rita).count(), 10)
        difunto = TipoEventoCapillaModel.objects.get(capilla=self.rita, tipo_evento__codigo='MISA_DIFUNTO')
        self.assertEqual((str(difunto.precio), difunto.tipo_evento.admite_varias_intenciones), ('120.00', True))
        catalogo()  # idempotente
        self.assertEqual(TipoEventoCapillaModel.objects.count(), 21)

    def test_catalogo_general_solo_lo_ve_la_administracion(self):
        self.assertEqual(self.client.get(URL_TIPOS).status_code, status.HTTP_401_UNAUTHORIZED)
        for u in (self.rector, self.parroco, self.secretario, self.feligres):
            self.client.force_authenticate(u)
            self.assertEqual(self.client.get(URL_TIPOS).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.admin)
        self.assertEqual(len(self.client.get(URL_TIPOS).data), 11)

    def test_rector_edita_precio_y_estado_solo_en_su_capilla(self):
        self.client.force_authenticate(self.rector)
        propia, ajena = oferta(self.rita, 'MISA_SALUD'), oferta(self.gran_poder, 'MISA_SALUD')
        r = self.client.patch(f'{URL_OFERTAS}{propia}/', {'precio': '300'}, format='json')
        self.assertEqual((r.status_code, r.data['precio']), (status.HTTP_200_OK, '300.00'))
        self.assertEqual(self.client.delete(f'{URL_OFERTAS}{propia}/').data['estado'], 'INACTIVO')
        self.assertEqual(self.client.patch(f'{URL_OFERTAS}{ajena}/', {'precio': '1'}, format='json').status_code,
                         status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(f'{URL_OFERTAS}{ajena}/').status_code, status.HTTP_404_NOT_FOUND)
        # El tipo es de todas: su nombre no se cambia desde una capilla
        self.assertFalse(r.data['tipo_propio'])
        self.assertEqual(self.client.patch(f'{URL_OFERTAS}{propia}/tipo/', {'nombre': 'X'}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)
        # Habilitar tipos del catálogo general es de la administración
        prestes = TipoEventoModel.objects.get(codigo='MISA_PRESTES_MAYORES')
        r = self.client.post(URL_OFERTAS, {'capilla': str(self.rita.id), 'tipo_evento': str(prestes.id)}, format='json')
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_rector_crea_y_edita_tipos_de_su_capilla(self):
        url = f'{URL_OFERTAS}nuevo-tipo/'
        datos = {'capilla': str(self.rita.id), 'nombre': 'misa de aspirantes', 'precio_base': '80', 'es_comun': True}
        for u in (self.secretario, self.feligres):
            self.client.force_authenticate(u)
            self.assertEqual(self.client.post(url, datos, format='json').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.rector)
        self.assertEqual(self.client.post(url, {**datos, 'capilla': str(self.gran_poder.id)}, format='json').status_code,
                         status.HTTP_403_FORBIDDEN)
        for mal in ({'nombre': ''}, {'capilla': 'x'}, {'precio_base': '-1'}):
            self.assertEqual(self.client.post(url, {**datos, **mal}, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        r = self.client.post(url, datos, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual((r.data['tipo_nombre'], r.data['tipo_codigo'], r.data['precio'], r.data['es_comun'], r.data['tipo_propio']),
                         ('MISA DE ASPIRANTES', 'MISA_DE_ASPIRANTES', '80.00', False, True))
        self.assertEqual(TipoEventoCapillaModel.objects.filter(tipo_evento_id=r.data['tipo_evento']).count(), 1)
        self.assertEqual(self.client.post(url, datos, format='json').data['tipo_codigo'], 'MISA_DE_ASPIRANTES_2')
        editar = f"{URL_OFERTAS}{r.data['id']}/tipo/"
        e = self.client.patch(editar, {'nombre': 'misa nueva', 'precio_base': '90'}, format='json')
        self.assertEqual((e.status_code, e.data['tipo_nombre'], e.data['precio']), (status.HTTP_200_OK, 'MISA NUEVA', '90.00'))
        # Si la administración lo ofrece en otra capilla, el rector ya no cambia el tipo
        TipoEventoCapillaModel.objects.create(capilla=self.gran_poder, tipo_evento_id=r.data['tipo_evento'])
        self.assertEqual(self.client.patch(editar, {'nombre': 'OTRA'}, format='json').status_code, status.HTTP_400_BAD_REQUEST)

    def test_parroco_gestiona_los_tipos_solo_de_su_capilla(self):
        self.client.force_authenticate(self.parroco)
        propia, ajena = oferta(self.rita, 'BAUTISMO'), oferta(self.gran_poder, 'BAUTISMO')
        r = self.client.patch(f'{URL_OFERTAS}{propia}/', {'precio': '310'}, format='json')
        self.assertEqual((r.status_code, r.data['precio']), (status.HTTP_200_OK, '310.00'))
        self.assertEqual(self.client.delete(f'{URL_OFERTAS}{propia}/').data['estado'], 'INACTIVO')
        self.assertEqual(self.client.patch(f'{URL_OFERTAS}{ajena}/', {'precio': '1'}, format='json').status_code,
                         status.HTTP_404_NOT_FOUND)
        for capilla, codigo in ((self.rita, status.HTTP_201_CREATED), (self.gran_poder, status.HTTP_403_FORBIDDEN)):
            r = self.client.post(f'{URL_OFERTAS}nuevo-tipo/', {'capilla': str(capilla.id), 'nombre': 'NUEVA', 'precio_base': '50'},
                                 format='json')
            self.assertEqual(r.status_code, codigo, r.data)

    def test_migracion_de_precios_de_santisima_trinidad_y_santuario(self):
        sede = CapillaModel.objects.create(nombre='SANTÍSIMA TRINIDAD', parroquia=self.parroquia, es_sede_principal=True)
        catalogo()
        migracion_precios.aplicar(apps, None)
        migracion_precios.aplicar(apps, None)  # idempotente
        activas = {o.tipo_evento.nombre: int(o.precio) for o in
                   TipoEventoCapillaModel.objects.select_related('tipo_evento').filter(capilla=sede, estado='ACTIVO')}
        self.assertEqual(activas, {
            'BAUTISMO': 350, 'CONFIRMACIÓN PARA ADULTO': 200, 'BAUTIZO Y CONFIRMACIÓN PARA ADULTOS': 350,
            'MISA DE DIFUNTO INDIVIDUAL': 120, 'MISA COMUNITARIA POR INTENCIÓN': 20, 'MISA DE PRESTES MAYORES': 600,
            'MISA DE SALUD': 350, 'PRIMERA COMUNIÓN': 50})
        santuario = dict(TipoEventoCapillaModel.objects.filter(capilla=self.gran_poder, estado='ACTIVO')
                         .values_list('tipo_evento__codigo', 'precio'))
        self.assertEqual({k: int(v) for k, v in santuario.items()}, {
            'BAUTISMO': 350, 'MATRIMONIO': 500, 'MISA_DIFUNTO': 120, 'MISA_FIESTA': 500, 'MISA_PRESTES_MAYORES': 500,
            'MISA_SALUD': 300})
        self.assertFalse(TipoEventoCapillaModel.objects.filter(estado='ACTIVO', precio=0).exists())

    def test_solo_admin_crea_edita_y_da_de_baja_tipos(self):
        tipo = TipoEventoModel.objects.get(codigo='OTRO')
        for u in (self.rector, self.parroco, self.secretario, self.feligres):
            self.client.force_authenticate(u)
            self.assertEqual(self.client.post(URL_TIPOS, {'codigo': 'X', 'nombre': 'X'}, format='json').status_code,
                             status.HTTP_403_FORBIDDEN)
            self.assertEqual(self.client.patch(f'{URL_TIPOS}{tipo.id}/', {'nombre': 'Y'}, format='json').status_code,
                             status.HTTP_403_FORBIDDEN)
            self.assertEqual(self.client.delete(f'{URL_TIPOS}{tipo.id}/').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.admin)
        r = self.client.post(URL_TIPOS, {'codigo': 'bendicion casa', 'nombre': 'bendición de casa',
                                         'categoria': 'BENDICION', 'precio_base': '80'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual((r.data['codigo'], r.data['nombre']), ('BENDICION_CASA', 'BENDICIÓN DE CASA'))
        # común nuevo: se ofrece en todas las capillas activas con su precio base
        self.assertEqual(TipoEventoCapillaModel.objects.filter(tipo_evento_id=r.data['id'], precio=80).count(), 2)
        self.assertEqual(self.client.patch(f'{URL_TIPOS}{tipo.id}/', {'codigo': 'OTRO2'}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)

    def test_delete_es_baja_logica(self):
        tipo = TipoEventoModel.objects.get(codigo='OTRO')
        self.client.force_authenticate(self.admin)
        r = self.client.delete(f'{URL_TIPOS}{tipo.id}/')
        self.assertEqual((r.status_code, r.data['estado']), (status.HTTP_200_OK, 'INACTIVO'))
        self.assertTrue(TipoEventoModel.objects.filter(pk=tipo.id).exists())
        fila = oferta(self.rita, 'MISA')
        self.assertEqual(self.client.delete(f'{URL_OFERTAS}{fila}/').data['estado'], 'INACTIVO')
        self.assertTrue(TipoEventoCapillaModel.objects.filter(pk=fila).exists())

    def test_oferta_unica_por_capilla_y_tipo(self):
        self.client.force_authenticate(self.admin)
        tipo = TipoEventoModel.objects.get(codigo='MISA')
        r = self.client.post(URL_OFERTAS, {'capilla': str(self.rita.id), 'tipo_evento': str(tipo.id), 'precio': '10'},
                             format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        prestes = TipoEventoModel.objects.get(codigo='MISA_PRESTES_MAYORES')
        r = self.client.post(URL_OFERTAS, {'capilla': str(self.rita.id), 'tipo_evento': str(prestes.id), 'precio': '450'},
                             format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual(self.client.post(URL_OFERTAS, {'capilla': str(self.rita.id)}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)

    def test_secretario_y_feligres_no_editan_precios_y_lectura_por_jurisdiccion(self):
        fila = oferta(self.rita, 'MISA_SALUD')
        for u in (self.secretario, self.feligres):
            self.client.force_authenticate(u)
            self.assertEqual(self.client.patch(f'{URL_OFERTAS}{fila}/', {'precio': '1'}, format='json').status_code,
                             status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.parroco)
        capillas = {x['capilla'] for x in self.client.get(URL_OFERTAS).data}
        self.assertEqual(capillas, {self.rita.id})
        self.client.force_authenticate(self.admin)
        r = self.client.patch(f'{URL_OFERTAS}{fila}/', {'precio': '400'}, format='json')
        self.assertEqual((r.status_code, r.data['precio']), (status.HTTP_200_OK, '400.00'))
        self.assertEqual(self.client.patch(f'{URL_OFERTAS}{fila}/', {'precio': '-1'}, format='json').status_code,
                         status.HTTP_400_BAD_REQUEST)

    def test_feligres_ve_solo_ofertas_activas(self):
        TipoEventoCapillaModel.objects.filter(pk=oferta(self.rita, 'MISA')).update(estado='INACTIVO')
        self.client.force_authenticate(self.feligres)
        datos = self.client.get(URL_OFERTAS, {'capilla': str(self.rita.id)}).data
        self.assertEqual(len(datos), 8)
        self.assertFalse({'MISA', 'OTRO'} & {x['tipo_codigo'] for x in datos})

    def test_capilla_nueva_recibe_tipos_comunes(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post('/api/sacramentos/capillas/', {'nombre': 'NUEVA', 'parroquia': str(self.parroquia.id),
                                                            'whatsapp': '+591 712 34567'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual(r.data['whatsapp'], '59171234567')
        codigos = set(TipoEventoCapillaModel.objects.filter(capilla_id=r.data['id'])
                      .values_list('tipo_evento__codigo', flat=True))
        self.assertEqual(len(codigos), 9)
        self.assertFalse({'MISA_PRESTES_MAYORES', 'OTRO'} & codigos)
        r = self.client.post('/api/sacramentos/capillas/', {'nombre': 'OTRA', 'parroquia': str(self.parroquia.id),
                                                            'whatsapp': '123'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)


class ExternasYOtroTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.parroquia = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        cls.real = CapillaModel.objects.create(nombre='SANTA RITA', parroquia=cls.parroquia)
        cls.externa = CapillaModel.objects.create(nombre='EXTERNA', parroquia=cls.parroquia,
                                                  legacy_source='access_tabparroquias', legacy_ref='9')
        catalogo()

    def test_externas_de_access_quedan_inactivas_y_las_reales_activas(self):
        self.assertEqual(TipoEventoCapillaModel.objects.filter(capilla=self.externa).count(), 10)
        self.assertFalse(TipoEventoCapillaModel.objects.filter(capilla=self.externa, estado='ACTIVO').exists())
        self.assertEqual(TipoEventoCapillaModel.objects.filter(capilla=self.real, estado='ACTIVO').count(), 9)
        # capilla importada después (script de Access) y tipo común nuevo: también inactivos en externas
        from apps.liturgia.adapters.secondary.repositories import ofrecer_tipos_comunes
        otra = CapillaModel.objects.create(nombre='EXTERNA 2', parroquia=self.parroquia, legacy_source='access_tabparroquias')
        ofrecer_tipos_comunes(otra)
        self.assertEqual(set(TipoEventoCapillaModel.objects.filter(capilla=otra).values_list('estado', flat=True)), {'INACTIVO'})
        self.client.force_authenticate(usuario('admin', 'ADMINISTRADOR'))
        r = self.client.post(URL_TIPOS, {'codigo': 'NUEVO', 'nombre': 'NUEVO'}, format='json')
        estados = dict(TipoEventoCapillaModel.objects.filter(tipo_evento_id=r.data['id']).values_list('capilla__nombre', 'estado'))
        self.assertEqual((estados['SANTA RITA'], estados['EXTERNA']), ('ACTIVO', 'INACTIVO'))

    def test_otro_dado_de_baja_sin_borrar_y_no_se_puede_elegir(self):
        otro = TipoEventoModel.objects.get(codigo='OTRO')
        self.assertEqual(otro.estado, 'INACTIVO')
        self.assertFalse(otro.capillas.filter(estado='ACTIVO').exists())
        self.client.force_authenticate(usuario('admin', 'ADMINISTRADOR'))
        from django.utils import timezone
        from datetime import timedelta
        r = self.client.post('/api/liturgia/eventos/', {
            'capilla': str(self.real.id), 'tipo_evento_capilla': oferta(self.real, 'OTRO'),
            'fecha_hora_inicio': (timezone.now() + timedelta(days=1)).isoformat()}, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('no está activo', r.data['detail'])


class MigracionTiposExistentesTests(TransactionTestCase):
    """Los eventos con el campo `tipo` antiguo pasan a la oferta de su capilla, sin perder ninguno, y se puede revertir."""
    antes = [('liturgia', '0002_tipos_evento')]
    despues = [('liturgia', '0004_evento_tipo_obligatorio')]

    def migrar(self, destino):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(destino)
        return executor.loader.project_state(destino).apps

    def tearDown(self):
        self.migrar(self.despues)

    def test_mapeo_y_reversion(self):
        old = self.migrar(self.antes)
        Parroquia, Capilla = old.get_model('sacramentos', 'ParroquiaModel'), old.get_model('sacramentos', 'CapillaModel')
        Evento = old.get_model('liturgia', 'EventoLiturgicoModel')
        capilla = Capilla.objects.create(nombre='C1', parroquia=Parroquia.objects.create(nombre='P', diocesis='D'))
        autor = User.objects.create(username='root')
        from django.utils import timezone
        ahora = timezone.now()
        for tipo in ('MISA_DIFUNTOS', 'BAUTISMO_COLECTIVO', 'MISA'):
            Evento.objects.create(capilla=capilla, tipo=tipo, titulo=tipo, fecha_hora_inicio=ahora,
                                  fecha_hora_fin=ahora, registrado_por_id=autor.id)

        new = self.migrar(self.despues)
        Evento = new.get_model('liturgia', 'EventoLiturgicoModel')
        self.assertEqual(Evento.objects.count(), 3)
        mapeo = dict(Evento.objects.values_list('titulo', 'tipo_evento_capilla__tipo_evento__codigo'))
        self.assertEqual(mapeo, {'MISA_DIFUNTOS': 'MISA_DIFUNTO', 'BAUTISMO_COLECTIVO': 'BAUTISMO', 'MISA': 'MISA'})
        self.assertEqual(set(Evento.objects.values_list('tipo_evento_capilla__capilla_id', flat=True)), {capilla.id})

        old = self.migrar(self.antes)
        Evento = old.get_model('liturgia', 'EventoLiturgicoModel')
        self.assertEqual(dict(Evento.objects.values_list('titulo', 'tipo')),
                         {'MISA_DIFUNTOS': 'MISA_DIFUNTOS', 'BAUTISMO_COLECTIVO': 'BAUTISMO_COLECTIVO', 'MISA': 'MISA'})
