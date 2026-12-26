"""Auditoría de todo el sistema: qué se registra, quién lo ve y que ninguna tabla nueva quede fuera. Base temporal."""
from unittest.mock import patch

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import RequestFactory
from rest_framework import status
from rest_framework.test import APITestCase

from apps.common import auditoria
from apps.liturgia.models import TipoEventoCapillaModel, TipoEventoModel
from apps.roles.models import RolModel
from apps.sacramentos.models import (
    AuditoriaCambioModel, AuditoriaPartidaModel, CapillaModel, LibroSacramentalModel, ParroquiaModel, PartidaBaseModel,
    PersonaModel,
)
from apps.sacramentos.tests.test_permisos_institucion import usuario

User = get_user_model()
AUDITORIA = '/api/sacramentos/auditorias/'


class AuditoriaSistemaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.parroquia = ParroquiaModel.objects.create(nombre='P1', diocesis='D')
        cls.capilla = CapillaModel.objects.create(nombre='C1', parroquia=cls.parroquia, telefono='111')
        cls.otra = CapillaModel.objects.create(nombre='C2', parroquia=cls.parroquia)
        cls.secretario = usuario('secretario', 'SECRETARIO', cls.capilla)
        cls.rector = usuario('rector', 'RECTOR', cls.capilla)
        cls.rector_otra = usuario('rector2', 'RECTOR', cls.otra)
        cls.admin = usuario('admin', 'ADMINISTRADOR')

    def cambios(self, **filtro):
        return list(AuditoriaCambioModel.objects.filter(**filtro).order_by('created_at'))

    def test_toda_tabla_del_sistema_esta_clasificada_y_captura_update(self):
        for modelo in apps.get_models():
            if not modelo.__module__.startswith('apps.'):
                continue
            tabla = modelo._meta.db_table
            with self.subTest(tabla=tabla):
                self.assertNotEqual(tabla in auditoria.MODULO_DE_TABLA, tabla in auditoria.SIN_AUDITAR)
                # User conserva el manager de Django: sus cambios pasan siempre por save() y m2m
                if tabla in auditoria.MODULO_DE_TABLA and tabla not in auditoria.TABLAS_DE_PARTIDAS | {'usuarios'}:
                    self.assertIsInstance(modelo._default_manager, auditoria.AuditoriaManager)

    def test_sin_peticion_no_registra(self):
        self.assertEqual(AuditoriaCambioModel.objects.count(), 0)

    def test_editar_guarda_solo_lo_que_cambio_con_usuario(self):
        self.client.force_authenticate(self.rector)
        url = f'/api/sacramentos/capillas/{self.capilla.id}/'
        self.assertEqual(self.client.patch(url, {'telefono': '222'}).status_code, status.HTTP_200_OK)
        self.client.patch(url, {'telefono': '222'})  # sin cambios: no agrega nada
        c, = self.cambios()
        self.assertEqual((c.tabla, c.accion, c.usuario, c.capilla), ('capillas', 'MODIFICACION', self.rector, self.capilla))
        self.assertEqual((c.datos_anteriores, c.datos_nuevos), ({'telefono': '111'}, {'telefono': '222'}))

    def test_crear_y_dar_de_baja(self):
        self.client.force_authenticate(self.rector)
        r = self.client.post('/api/sacramentos/personas/', {'nombres': 'ANA', 'apellido_paterno': 'X'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.client.delete(f"/api/sacramentos/personas/{r.data['id']}/")
        alta, baja = self.cambios(tabla='personas')
        self.assertEqual((alta.accion, alta.datos_nuevos['nombres'], alta.datos_anteriores), ('CREACION', 'ANA', None))
        self.assertEqual((baja.accion, baja.datos_nuevos), ('DESACTIVACION', {'estado': 'INACTIVO'}))

    def test_update_y_bulk_create_se_registran(self):
        TipoEventoModel.objects.all().update(estado='INACTIVO')
        TipoEventoModel.objects.create(codigo='T1', nombre='T UNO', precio_base='50')
        self.client.force_authenticate(self.admin)
        r = self.client.post('/api/sacramentos/capillas/', {'nombre': 'NUEVA', 'parroquia': str(self.parroquia.id)}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        oferta, = self.cambios(tabla='tipos_evento_capilla')
        self.assertEqual((oferta.accion, oferta.registro, str(oferta.capilla_id)), ('CREACION', 'T UNO', r.data['id']))
        self.assertEqual(oferta.datos_nuevos['precio'], '50.00')

        peticion = RequestFactory().post('/api/x/')
        peticion.user = self.admin
        auditoria.AuditoriaMiddleware(lambda _: TipoEventoCapillaModel.objects.filter(pk=oferta.registro_id).update(precio=70))(peticion)
        c = self.cambios(tabla='tipos_evento_capilla')[-1]
        self.assertEqual((c.datos_anteriores, c.datos_nuevos), ({'precio': '50.00'}, {'precio': '70.00'}))

    def test_cuenta_una_sola_fila_con_rol_y_sin_contrasena(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post('/api/auth/users/', {
            'username': 'nueva', 'password': 'Clave-de-prueba-77', 'email': 'n@x.test', 'role': 'SECRETARIO', 'nombres': 'A',
            'apellido_paterno': 'B', 'capillas': [str(self.capilla.id)]}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        nueva = User.objects.get(username='nueva')
        alta, = self.cambios(tabla='usuarios')
        self.assertEqual((alta.accion, alta.datos_nuevos['rol']), ('CREACION', ['SECRETARIO']))
        self.assertIn('C1', alta.datos_nuevos['capillas'][0])

        # Guardar la cuenta sin cambiar nada quita y vuelve a poner el rol: no es un cambio
        self.client.patch(f'/api/auth/users/{nueva.id}/', {'role': 'SECRETARIO'}, format='json')
        self.assertEqual(len(self.cambios(tabla='usuarios')), 1)
        self.client.patch(f'/api/auth/users/{nueva.id}/', {'password': 'Otra-clave-88'}, format='json')
        cambio = self.cambios(tabla='usuarios')[-1]
        self.assertEqual(cambio.datos_nuevos, {'contraseña': 'CAMBIADA'})
        self.client.post(f'/api/auth/users/{nueva.id}/toggle_active/')
        self.assertEqual(self.cambios(tabla='usuarios')[-1].accion, 'DESACTIVACION')
        nueva.refresh_from_db()
        guardado = str([(c.datos_anteriores, c.datos_nuevos) for c in self.cambios()])
        for secreto in ('Clave-de-prueba-77', 'Otra-clave-88', nueva.password):
            self.assertNotIn(secreto, guardado)

    def test_permisos_de_rol_y_registro_publico(self):
        rol = RolModel.objects.create(codigo='R1', nombre='R1')
        peticion = RequestFactory().post('/api/x/')
        peticion.user = self.admin
        permiso = User._meta.get_field('user_permissions').related_model.objects.first()
        auditoria.AuditoriaMiddleware(lambda _: rol.permisos.set([permiso]))(peticion)
        self.assertEqual(self.cambios(tabla='roles')[0].datos_nuevos, {'permisos': [permiso.name]})

        self.client.force_authenticate(None)
        r = self.client.post('/api/auth/registro/', {'username': 'fiel', 'password': 'Clave-larga-55', 'nombres': 'F',
                                                     'apellido_paterno': 'G'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertIsNone(self.cambios(tabla='usuarios')[0].usuario)

    def test_lo_revertido_no_queda(self):
        peticion = RequestFactory().post('/api/x/')
        peticion.user = self.admin

        def vista(_):
            persona = PersonaModel.objects.create(nombres='A', apellido_paterno='B')
            try:
                with transaction.atomic():
                    CapillaModel.objects.filter(pk=self.capilla.pk).update(telefono='999')
                    raise ValueError
            except ValueError:
                pass
            CapillaModel.objects.filter(pk=self.capilla.pk).update(ciudad='EL ALTO')
            persona.delete()
        auditoria.AuditoriaMiddleware(vista)(peticion)
        self.assertEqual([c.datos_nuevos for c in self.cambios(tabla='capillas')], [{'ciudad': 'EL ALTO'}])
        self.assertEqual([c.accion for c in self.cambios(tabla='personas')], ['CREACION', 'ELIMINACION'])
        self.assertIsNone(auditoria._peticion.get())

    def test_si_falla_la_auditoria_no_cambia_el_dato(self):
        peticion = RequestFactory().post('/api/x/')
        peticion.user = self.admin
        with patch.object(auditoria, '_registrar', side_effect=RuntimeError), self.assertRaises(RuntimeError):
            auditoria.AuditoriaMiddleware(lambda _: CapillaModel.objects.all().update(telefono='9'))(peticion)
        self.capilla.refresh_from_db()
        self.assertEqual(self.capilla.telefono, '111')

    def test_lista_une_partidas_y_cambios_con_filtros_y_jurisdiccion(self):
        libro = LibroSacramentalModel.objects.create(capilla=self.capilla, tipo_sacramento='BAUTISMO', numero_libro='1',
                                                     fecha_apertura='2020-01-01')
        partida = PartidaBaseModel.objects.create(libro=libro, numero_folio='7', numero_partida='8',
                                                  fecha_sacramento='2020-01-01', registrado_por=self.secretario)
        AuditoriaPartidaModel.objects.create(partida=partida, usuario=self.secretario, accion='CREACION')
        self.client.force_authenticate(self.secretario)
        self.client.post('/api/sacramentos/personas/', {'nombres': 'ANA', 'apellido_paterno': 'X'}, format='json')
        self.assertEqual(self.client.get(AUDITORIA).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.rector)
        self.client.patch(f'/api/sacramentos/capillas/{self.capilla.id}/', {'telefono': '222'})

        def lista(**p):
            return self.client.get(AUDITORIA, p).data
        self.assertEqual([f['modulo'] for f in lista()['results']], ['CAPILLAS', 'PERSONAS', 'PARTIDAS'])
        self.assertEqual([f['modulo'] for f in lista(page_size=1, page=2)['results']], ['PERSONAS'])
        self.assertEqual(lista(modulo='PARTIDAS')['results'][0]['elemento'], 'PARTIDA DE BAUTISMO')
        self.assertEqual(lista(modulo='CAPILLAS')['count'], 1)
        self.assertEqual(lista(accion='CREACION')['count'], 2)
        self.assertEqual(lista(search='ana x')['count'], 1)
        self.assertEqual(lista(capilla=str(self.capilla.id))['count'], 2)
        ident = lista(modulo='CAPILLAS')['results'][0]['id']
        self.assertEqual(self.client.get(f'{AUDITORIA}{ident}/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.delete(f'{AUDITORIA}{ident}/').status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.rector_otra)
        self.assertEqual(lista()['count'], 0)
        self.assertEqual(self.client.get(f'{AUDITORIA}{ident}/').status_code, status.HTTP_404_NOT_FOUND)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(AUDITORIA).status_code, status.HTTP_401_UNAUTHORIZED)
