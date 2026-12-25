"""Horarios de misa del Santuario y de la sede: hora en punto, 1 hora exacta y franja ocasional. Base temporal de tests."""
from datetime import datetime, time, timedelta
from importlib import import_module

from django.apps import apps
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.liturgia.models import BloqueoCalendarioModel, EventoLiturgicoModel, HorarioAtencionModel, TipoEventoModel
from apps.liturgia.tests.test_horarios import usuario
from apps.liturgia.tests.utils import catalogo, oferta
from apps.sacramentos.models import CapillaModel, ParroquiaModel

EVENTOS = '/api/liturgia/eventos/'


class HorariosDeMisaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        p = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        datos = dict(parroquia=p, whatsapp='59171234567', telefono='2222222', direccion='AV. X')
        cls.santuario = CapillaModel.objects.create(nombre='SANTUARIO "JESÚS DEL GRAN PODER"', **datos)
        cls.sede = CapillaModel.objects.create(nombre='SANTÍSIMA TRINIDAD', es_sede_principal=True, **datos)
        cls.externa = CapillaModel.objects.create(nombre='GRAN PODER DE ORURO', parroquia=p, legacy_source='ACCESS')
        catalogo()
        usuario('rector', 'RECTOR', cls.santuario)
        cls.secretario = usuario('secretario', 'SECRETARIO', cls.santuario)
        cls.admin = usuario('admin', 'ADMINISTRADOR')
        cls.feligres = usuario('feligres', 'FELIGRES')
        cls.vieja = HorarioAtencionModel.objects.create(capilla=cls.santuario, dia_semana=2, hora_inicio=time(8), hora_fin=time(17))
        import_module('apps.liturgia.migrations.0018_horarios_de_misa').cargar(apps, None)
        # Una semana futura completa sin feriados
        lunes = timezone.localdate() + timedelta(days=7 - timezone.localdate().weekday())
        while BloqueoCalendarioModel.objects.filter(estado='ACTIVO', inicio__date__lt=lunes + timedelta(days=7), fin__date__gt=lunes).exists():
            lunes += timedelta(days=7)
        cls.lunes = lunes

    def crear(self, dia, hora, minuto=0, capilla=None, codigo='MISA', url=EVENTOS, **extra):
        capilla = capilla or self.santuario
        inicio = timezone.make_aware(datetime.combine(self.lunes + timedelta(days=dia), time(hora, minuto)))
        return self.client.post(url, {'capilla': str(capilla.id), 'tipo_evento_capilla': oferta(capilla, codigo),
                                      'fecha_hora_inicio': inicio.isoformat(), **extra}, format='json')

    def horas_aceptadas(self, capilla):
        """Horas en que se acepta una misa cada día de la semana, probando de 6:00 a 21:00."""
        return [[h for h in range(6, 22) if self.crear(d, h, capilla=capilla).status_code == 201] for d in range(7)]

    def test_horas_de_cada_iglesia(self):
        self.client.force_authenticate(self.admin)
        lmv, mj = [10, 11, 12, 16, 17, 18, 19], [16, 17]
        self.assertEqual(self.horas_aceptadas(self.santuario), [lmv, mj, lmv, mj, lmv, [10, 11, 12], [7, 9, 10, 11, 12]])
        self.assertEqual(self.horas_aceptadas(self.sede)[:5], [[10, 11, 12, 16, 17, 18]] * 5)

    def test_franjas_anteriores_inactivas_y_externas_sin_tocar(self):
        self.vieja.refresh_from_db()
        self.assertEqual(self.vieja.estado, 'INACTIVO')
        self.assertFalse(self.externa.horarios_atencion.exists())

    def test_misa_en_punto_y_de_una_hora(self):
        self.client.force_authenticate(self.secretario)
        for minuto in (15, 30, 1):
            r = self.crear(0, 10, minuto)
            self.assertEqual(r.status_code, 400)
            self.assertIn('en punto', r.data['detail'])
        for duracion in (45, 90):
            self.assertIn('1 hora', self.crear(0, 10, duracion_minutos=duracion).data['detail'])
        # La regla es de las misas: un matrimonio puede empezar 10:30
        self.assertEqual(self.crear(0, 10, 30, codigo='MATRIMONIO').status_code, 201)
        # Al editar tampoco se puede mover a una hora con minutos
        r = self.crear(4, 11)
        self.assertEqual(r.status_code, 201, r.data)
        mover = timezone.make_aware(datetime.combine(self.lunes + timedelta(days=4), time(11, 30)))
        url = f"{EVENTOS}{r.data['id']}/"
        self.assertEqual(self.client.patch(url, {'fecha_hora_inicio': mover.isoformat()}, format='json').status_code, 400)
        # Una misa anterior a la regla conserva su hora si solo se edita otro dato
        EventoLiturgicoModel.objects.filter(pk=r.data['id']).update(fecha_hora_inicio=mover, fecha_hora_fin=mover + timedelta(hours=1))
        self.assertEqual(self.client.patch(url, {'observaciones': 'x'}, format='json').status_code, 200)

    def test_19_horas_solo_la_registra_el_personal(self):
        reservas = '/api/liturgia/reservas/'
        misa = dict(codigo='MISA_DIFUNTO', url=reservas, solicitante_nombre='X')
        self.client.force_authenticate(self.feligres)
        self.assertEqual(self.crear(0, 19, **misa).status_code, 400)
        self.assertEqual(self.crear(0, 18, 30, **misa).status_code, 400)
        self.assertEqual(self.crear(0, 18, **misa).status_code, 201)
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.crear(0, 19, codigo='MISA_DIFUNTO').status_code, 201)
        # Ya abierta por el personal, el feligrés puede sumar su intención
        self.client.force_authenticate(self.feligres)
        r = self.crear(0, 19, **misa)
        self.assertEqual(r.status_code, 201, r.data)
        # Y no figura entre los espacios libres públicos
        self.client.force_authenticate(None)
        r = self.client.get(f'/api/liturgia/publico/capillas/{self.santuario.id}/semana/',
                            {'desde': self.lunes.isoformat(), 'hasta': self.lunes.isoformat()})
        self.assertEqual([(timezone.localtime(x['inicio']).hour, timezone.localtime(x['fin']).hour) for x in r.data['libres']],
                         [(10, 13), (16, 19)])

    def test_misa_fija_y_duracion_del_tipo(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post('/api/liturgia/horarios-misa/', {
            'capilla': str(self.santuario.id), 'dia_semana': 6, 'hora': '10:30',
            'tipo_evento_capilla': oferta(self.santuario, 'MISA')}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('en punto', str(r.data['hora']))
        of = f"/api/liturgia/tipos-evento-capilla/{oferta(self.santuario, 'MISA')}/"
        self.assertEqual(self.client.patch(of, {'duracion_minutos': 45}, format='json').status_code, 400)
        tipo = f"/api/liturgia/tipos-evento/{TipoEventoModel.objects.get(codigo='MISA').id}/"
        self.assertEqual(self.client.patch(tipo, {'duracion_minutos': 90}, format='json').status_code, 400)
        self.assertEqual(self.client.patch(tipo, {'duracion_minutos': 60}, format='json').status_code, 200)
