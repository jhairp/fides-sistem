"""Horarios de atención, grilla de misas, bloqueos y disponibilidad: dominio puro y API. Base temporal de tests."""
from datetime import datetime, time, timedelta
from importlib import import_module
from unittest import TestCase as UnitTestCase
from zoneinfo import ZoneInfo

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.liturgia.domain.evento import EventoError
from apps.liturgia.domain.horarios import (
    BloqueoConEventosError, FueraDeHorarioError, espacios_libres, restar, validar_en_horario,
    validar_rango_horas, verificar_bloqueo_sin_eventos,
)
from apps.liturgia.models import BloqueoCalendarioModel, HorarioAtencionModel
from apps.liturgia.tests.utils import catalogo, oferta
from apps.sacramentos.models import CapillaModel, ParroquiaModel

LP = ZoneInfo('America/La_Paz')
User = get_user_model()


def h(hora, minuto=0, dia=1):
    return datetime(2027, 3, dia, hora, minuto, tzinfo=LP)


class DominioHorariosTests(UnitTestCase):
    def test_restar_intervalos(self):
        self.assertEqual(restar([(h(8), h(12))], [(h(9), h(10)), (h(11), h(13))]), [(h(8), h(9)), (h(10), h(11))])
        self.assertEqual(restar([(h(8), h(9))], [(h(9), h(10))]), [(h(8), h(9))])  # solo se tocan

    def test_validar_en_horario(self):
        atencion, descansos = [(h(8), h(12))], [(h(10), h(11))]
        validar_en_horario(h(8), h(9), atencion, descansos, [])
        validar_en_horario(h(20), h(21), [], [], [])  # sin horarios configurados no se restringe
        with self.assertRaises(FueraDeHorarioError):
            validar_en_horario(h(11, 30), h(12, 30), atencion, descansos, [])
        with self.assertRaises(FueraDeHorarioError):
            validar_en_horario(h(10, 30), h(10, 45), atencion, descansos, [])
        with self.assertRaisesRegex(FueraDeHorarioError, 'FERIADO'):
            validar_en_horario(h(8), h(9), atencion, [], [{'inicio': h(0), 'fin': h(0, dia=2), 'motivo': 'FERIADO'}])
        with self.assertRaises(EventoError):
            validar_rango_horas(time(10), time(9))

    def test_espacios_libres(self):
        libres = espacios_libres([(h(8), h(12))], [(h(10), h(11))], [], [(h(8), h(9)), (h(11), h(11, 30))])
        self.assertEqual(libres, [(h(9), h(10)), (h(11, 30), h(12))])
        self.assertEqual(espacios_libres([(h(8), h(12))], [], [{'inicio': h(0), 'fin': h(0, dia=2), 'motivo': 'RETIRO'}], []), [])

    def test_bloqueo_con_eventos_lista_los_eventos(self):
        verificar_bloqueo_sin_eventos([])
        with self.assertRaises(BloqueoConEventosError) as ctx:
            verificar_bloqueo_sin_eventos([{'titulo': 'MISA'}])
        self.assertEqual(ctx.exception.eventos, [{'titulo': 'MISA'}])


def usuario(nombre, rol, capilla=None):
    u = User.objects.create_user(username=nombre, password='x-no-usada')
    u.groups.add(Group.objects.get_or_create(name=rol)[0])
    if capilla:
        u.capillas.add(capilla)
    return u


def dia_libre():
    """Un día futuro sin bloqueos activos (evita feriados precargados)."""
    d = timezone.localdate() + timedelta(days=7)
    while BloqueoCalendarioModel.objects.filter(estado='ACTIVO', inicio__date__lte=d, fin__date__gt=d).exists():
        d += timedelta(days=1)
    return d


def en(d, hora, minuto=0):
    return timezone.make_aware(datetime.combine(d, time(hora, minuto)))


class HorariosApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        p = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        cls.capilla = CapillaModel.objects.create(nombre='C1', parroquia=p)
        cls.otra = CapillaModel.objects.create(nombre='C2', parroquia=p)
        catalogo()
        cls.admin = usuario('admin', 'ADMINISTRADOR')
        cls.parroco = usuario('parroco', 'PARROCO', cls.capilla)
        cls.secretario = usuario('secretario', 'SECRETARIO', cls.capilla)
        cls.feligres = usuario('feligres', 'FELIGRES')
        cls.dia = dia_libre()

    def horario(self, inicio='08:00', fin='12:00', clase='ATENCION', capilla=None, dia=None):
        return self.client.post('/api/liturgia/horarios-atencion/', {
            'capilla': str((capilla or self.capilla).id), 'dia_semana': self.dia.weekday() if dia is None else dia,
            'hora_inicio': inicio, 'hora_fin': fin, 'clase': clase}, format='json')

    def evento(self, hora, minuto=0, codigo='MATRIMONIO', duracion=60):
        return self.client.post('/api/liturgia/eventos/', {
            'capilla': str(self.capilla.id), 'tipo_evento_capilla': oferta(self.capilla, codigo),
            'fecha_hora_inicio': en(self.dia, hora, minuto).isoformat(), 'duracion_minutos': duracion}, format='json')

    def test_permisos_de_horarios(self):
        self.assertEqual(self.client.get('/api/liturgia/horarios-atencion/').status_code, status.HTTP_401_UNAUTHORIZED)
        for u in (self.secretario, self.feligres):
            self.client.force_authenticate(u)
            self.assertEqual(self.horario().status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.horario().status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.horario(capilla=self.otra).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.feligres)
        self.assertEqual(len(self.client.get('/api/liturgia/horarios-atencion/').data), 1)

    def test_validaciones_y_baja_logica(self):
        self.client.force_authenticate(self.admin)
        hid = self.horario().data['id']
        self.assertEqual(self.horario('11:00', '13:00').status_code, status.HTTP_400_BAD_REQUEST)  # solapa
        self.assertEqual(self.horario('11:00', '13:00', 'DESCANSO').status_code, status.HTTP_400_BAD_REQUEST)  # sale de atención
        self.assertEqual(self.horario('11:00', '12:00', 'DESCANSO').status_code, status.HTTP_201_CREATED)  # otra clase
        self.assertEqual(self.horario('15:00', '14:00').status_code, status.HTTP_400_BAD_REQUEST)
        r = self.client.delete(f'/api/liturgia/horarios-atencion/{hid}/')
        self.assertEqual((r.status_code, r.data['estado']), (status.HTTP_200_OK, 'INACTIVO'))
        self.assertTrue(HorarioAtencionModel.objects.filter(pk=hid).exists())

    def test_evento_respeta_atencion_descansos_y_bloqueos(self):
        self.client.force_authenticate(self.admin)
        self.horario()
        self.horario('10:00', '11:00', 'DESCANSO')
        self.assertIn('fuera del horario', self.evento(15).data['detail'])
        self.assertIn('descanso', self.evento(10, 15, duracion=30).data['detail'])
        self.assertEqual(self.evento(8).status_code, status.HTTP_201_CREATED)
        BloqueoCalendarioModel.objects.create(capilla=None, inicio=en(self.dia, 11), fin=en(self.dia, 12), motivo='RETIRO')
        self.assertIn('bloqueada', self.evento(11, duracion=30).data['detail'])

    def test_varias_intenciones_comparten_horario_y_exclusivos_no(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.evento(9, codigo='MISA_DIFUNTO').status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.evento(9, codigo='MISA_DIFUNTO').status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.evento(9).status_code, status.HTTP_400_BAD_REQUEST)

    def test_bloqueo_se_impide_si_hay_eventos(self):
        self.client.force_authenticate(self.admin)
        self.evento(9)
        url = '/api/liturgia/bloqueos/'
        datos = {'capilla': str(self.capilla.id), 'inicio': en(self.dia, 0).isoformat(),
                 'fin': en(self.dia + timedelta(days=1), 0).isoformat(), 'motivo': 'RETIRO', 'descripcion': 'retiro'}
        r = self.client.post(url, datos, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(len(r.data['eventos']), 1)
        self.assertEqual(set(r.data['eventos'][0]), {'id', 'titulo', 'tipo', 'capilla', 'fecha', 'hora'})
        r = self.client.post(url, {**datos, 'capilla': str(self.otra.id)}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual(r.data['descripcion'], 'RETIRO')
        # toda la parroquia también choca con el evento
        self.assertEqual(self.client.post(url, {**datos, 'capilla': None}, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        r = self.client.delete(f"{url}{r.data['id']}/")
        self.assertEqual(r.data['estado'], 'ANULADO')

    def test_cancelar_un_dia_no_toca_el_horario_permanente(self):
        self.client.force_authenticate(self.admin)
        hid = self.horario().data['id']
        r = self.client.post('/api/liturgia/bloqueos/', {
            'capilla': str(self.capilla.id), 'motivo': 'CANCELACION', 'descripcion': 'ATENCION CANCELADA',
            'inicio': en(self.dia, 0).isoformat(), 'fin': en(self.dia, 23, 59).isoformat()}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual(self.evento(9).status_code, status.HTTP_400_BAD_REQUEST)  # ese día no hay atención
        self.assertEqual(HorarioAtencionModel.objects.get(pk=hid).estado, 'ACTIVO')  # la grilla sigue igual
        dia, otro = self.dia, self.dia + timedelta(days=7)
        while BloqueoCalendarioModel.objects.filter(estado='ACTIVO', inicio__date__lte=otro, fin__date__gte=otro).exists():
            otro += timedelta(days=7)  # otra semana sin feriados
        self.dia = otro
        try:
            r = self.evento(9)
            self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)  # la semana siguiente rige
        finally:
            self.dia = dia

    def test_parroco_bloquea_solo_sus_capillas(self):
        self.client.force_authenticate(self.parroco)
        url = '/api/liturgia/bloqueos/'
        datos = {'inicio': en(self.dia, 0).isoformat(), 'fin': en(self.dia, 23).isoformat(), 'motivo': 'MANTENIMIENTO'}
        self.assertEqual(self.client.post(url, {**datos, 'capilla': str(self.capilla.id)}, format='json').status_code, 201)
        self.assertEqual(self.client.post(url, {**datos, 'capilla': str(self.otra.id)}, format='json').status_code, 403)
        self.assertEqual(self.client.post(url, {**datos, 'capilla': None}, format='json').status_code, 403)
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.client.post(url, {**datos, 'capilla': str(self.capilla.id)}, format='json').status_code, 403)

    def test_grilla_de_misas(self):
        self.client.force_authenticate(self.admin)
        url = '/api/liturgia/horarios-misa/'
        base = {'capilla': str(self.capilla.id), 'dia_semana': self.dia.weekday(), 'hora': '08:00',
                'tipo_evento_capilla': oferta(self.capilla, 'MISA_DIFUNTO'), 'precio_intencion': '20'}
        r = self.client.post(url, base, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual(self.client.post(url, base, format='json').status_code, status.HTTP_400_BAD_REQUEST)
        r = self.client.post(url, {**base, 'tipo_evento_capilla': oferta(self.otra, 'MISA')}, format='json')
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        # Con atención configurada: dentro de la atención y fuera de los descansos
        self.horario('09:00', '12:00')
        self.horario('10:00', '11:00', 'DESCANSO')
        misa = {**base, 'tipo_evento_capilla': oferta(self.capilla, 'MISA'), 'precio_intencion': None}
        for hora, codigo in (('07:00', 400), ('10:00', 400), ('11:30', 400), ('09:00', 201)):
            r = self.client.post(url, {**misa, 'hora': hora}, format='json')
            self.assertEqual(r.status_code, codigo, (hora, r.data))

    def test_disponibilidad(self):
        self.client.force_authenticate(self.admin)
        self.horario()
        self.horario('10:00', '11:00', 'DESCANSO')
        self.client.post('/api/liturgia/horarios-misa/', {
            'capilla': str(self.capilla.id), 'dia_semana': self.dia.weekday(), 'hora': '08:00',
            'tipo_evento_capilla': oferta(self.capilla, 'MISA_DIFUNTO'), 'precio_intencion': '20'}, format='json')
        self.evento(11, duracion=30)  # exclusivo
        self.client.force_authenticate(self.feligres)
        r = self.client.get('/api/liturgia/disponibilidad/', {'capilla': str(self.capilla.id), 'desde': self.dia.isoformat(),
                                                             'hasta': self.dia.isoformat()})
        self.assertEqual(r.status_code, status.HTTP_200_OK, r.data)
        self.assertTrue(r.data['configurado'])
        libres = [(timezone.localtime(x['inicio']).strftime('%H:%M'), timezone.localtime(x['fin']).strftime('%H:%M'))
                  for x in r.data['libres']]
        self.assertEqual(libres, [('09:00', '10:00'), ('11:30', '12:00')])
        self.assertEqual([(m['tipo_codigo'], m['precio'], m['admite_varias_intenciones']) for m in r.data['misas']],
                         [('MISA_DIFUNTO', '20.00', True)])
        self.assertEqual(self.client.get('/api/liturgia/disponibilidad/').status_code, status.HTTP_400_BAD_REQUEST)


class FeriadosTests(APITestCase):
    def test_feriados_bolivia_2027_precargados(self):
        import_module('apps.liturgia.migrations.0007_feriados_bolivia_2027').crear(apps, None)
        fechas = {timezone.localtime(b.inicio).date().isoformat() for b in
                  BloqueoCalendarioModel.objects.filter(capilla=None, motivo='FERIADO', inicio__year=2027)}
        self.assertEqual(len(fechas), 11)
        self.assertTrue({'2027-02-08', '2027-02-09', '2027-03-26', '2027-05-27'} <= fechas)
