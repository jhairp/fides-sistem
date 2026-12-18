"""Reservas y pagos: estados, sobrepago, método, permisos, exclusividad, puerto contable y migración. Base temporal."""
from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest import TestCase as UnitTestCase
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.contabilidad.adapters.secondary.repositories import NotificadorContableDjango
from apps.liturgia.domain.reservas import (
    ReservaError, estado_pago_evento, estado_por_pagos, monto_total, validar_anulacion, validar_pago,
)
from apps.liturgia.models import EventoLiturgicoModel, ReservaEventoModel
from apps.liturgia.tests.test_horarios import dia_libre, usuario
from apps.liturgia.tests.utils import catalogo, oferta
from apps.sacramentos.models import CapillaModel, ParroquiaModel

User = get_user_model()
RESERVAS = '/api/liturgia/reservas/'


class DominioReservasTests(UnitTestCase):
    def test_estados_y_validaciones(self):
        self.assertEqual(monto_total(Decimal('120'), 2), Decimal('240.00'))
        self.assertEqual([estado_por_pagos(Decimal('100'), Decimal(x)) for x in ('0', '40', '100')],
                         ['SOLICITADA', 'PAGO_PARCIAL', 'PAGADA'])
        with self.assertRaisesRegex(ReservaError, 'método'):
            validar_pago(Decimal('10'), '', Decimal('100'), 'SOLICITADA')
        with self.assertRaisesRegex(ReservaError, 'supera'):
            validar_pago(Decimal('101'), 'QR', Decimal('100'), 'SOLICITADA')
        with self.assertRaises(ReservaError):
            validar_pago(Decimal('0'), 'QR', Decimal('100'), 'SOLICITADA')
        with self.assertRaises(ReservaError):
            validar_anulacion('VALIDO', ' ')
        self.assertIsNone(estado_pago_evento(['CANCELADA']))
        self.assertEqual(estado_pago_evento(['PAGADA', 'PAGO_PARCIAL']), 'PAGO_PARCIAL')
        self.assertEqual(estado_pago_evento(['PAGADA', 'SOLICITADA']), 'PAGADA')
        self.assertEqual(estado_pago_evento(['SOLICITADA']), 'SOLICITADA')


class ReservasApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        p = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        # Completa (WhatsApp, teléfono, dirección y párroco): publicada para reservas de feligreses
        cls.capilla = CapillaModel.objects.create(nombre='C1', parroquia=p, whatsapp='59171234567', telefono='2222222',
                                                  direccion='AV. X')
        cls.otra = CapillaModel.objects.create(nombre='C2', parroquia=p)
        catalogo()
        cls.secretario = usuario('secretario', 'SECRETARIO', cls.capilla)
        cls.parroco = usuario('parroco', 'PARROCO', cls.capilla)
        cls.feligres = usuario('feligres', 'FELIGRES')
        cls.vecino = usuario('vecino', 'FELIGRES')
        cls.dia = dia_libre()

    def hora(self, h, m=0):
        return timezone.make_aware(datetime.combine(self.dia, time(h, m)))

    def solicitar(self, codigo='MISA_DIFUNTO', h=9, **extra):
        return self.client.post(RESERVAS, {'capilla': str(self.capilla.id), 'tipo_evento_capilla': oferta(self.capilla, codigo),
                                           'fecha_hora_inicio': self.hora(h).isoformat(), 'solicitante_nombre': 'familia x',
                                           'intencion': 'por x', **extra}, format='json')

    def pagar(self, reserva_id, monto, metodo='EFECTIVO'):
        return self.client.post(f'{RESERVAS}{reserva_id}/pagos/', {'monto': monto, 'metodo': metodo, 'nro_recibo': 'r1'}, format='json')

    def calendario(self):
        return self.client.get('/api/liturgia/eventos/', {'desde': self.dia.isoformat(), 'hasta': self.dia.isoformat()}).data

    def test_anonimo_401(self):
        self.assertEqual(self.client.get(RESERVAS).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_flujo_de_pagos_y_puerto_contable(self):
        self.client.force_authenticate(self.secretario)
        r = self.solicitar(cantidad=2)
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        rid = r.data['id']
        self.assertEqual((r.data['estado'], r.data['monto_total'], r.data['origen']), ('SOLICITADA', '240.00', 'PRESENCIAL'))
        self.assertEqual(self.calendario(), [])  # una solicitud sin pago no aparece ni aparta
        with patch.object(NotificadorContableDjango, 'reserva_pagada') as pagada:
            self.assertEqual(self.pagar(rid, '100', metodo='').status_code, status.HTTP_400_BAD_REQUEST)
            self.assertEqual(self.pagar(rid, '100', metodo='TARJETA').status_code, status.HTTP_400_BAD_REQUEST)
            r = self.pagar(rid, '100')
            self.assertEqual(r.data['reserva']['estado'], 'PAGO_PARCIAL')
            self.assertEqual(self.calendario()[0]['estado_pago'], 'PAGO_PARCIAL')
            self.assertEqual(self.calendario()[0]['saldo'], '140.00')
            self.assertEqual(self.pagar(rid, '141').status_code, status.HTTP_400_BAD_REQUEST)  # sobrepago
            r = self.pagar(rid, '140', metodo='QR')
            self.assertEqual((r.data['reserva']['estado'], r.data['reserva']['saldo']), ('PAGADA', '0.00'))
            pagada.assert_called_once_with(rid)
        # Anular: secretario no; párroco sí, con motivo; recalcula el estado y avisa a contabilidad
        pago_id = r.data['pago']['id']
        self.assertEqual(self.client.post(f'/api/liturgia/pagos/{pago_id}/anular/', {'motivo': 'x'}).status_code, 403)
        self.client.force_authenticate(self.parroco)
        self.assertEqual(self.client.post(f'/api/liturgia/pagos/{pago_id}/anular/', {}).status_code, 400)
        with patch.object(NotificadorContableDjango, 'reserva_deja_de_estar_pagada') as despagada:
            r = self.client.post(f'/api/liturgia/pagos/{pago_id}/anular/', {'motivo': 'recibo errado'})
            self.assertEqual((r.data['pago']['estado'], r.data['reserva']['estado']), ('ANULADO', 'PAGO_PARCIAL'))
            despagada.assert_called_once_with(rid)
        # Con pagos válidos no se cancela; DELETE nunca borra
        self.assertEqual(self.client.delete(f'{RESERVAS}{rid}/').status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(ReservaEventoModel.objects.filter(pk=rid).exists())

    def test_varias_intenciones_comparten_evento(self):
        self.client.force_authenticate(self.secretario)
        a, b = self.solicitar().data, self.solicitar().data
        self.assertEqual(a['evento'], b['evento'])
        self.pagar(a['id'], '120')
        self.assertEqual(self.calendario()[0]['intenciones'], 2)

    def test_exclusivo_pagado_bloquea_otro_pago(self):
        self.client.force_authenticate(self.secretario)
        a = self.solicitar('MATRIMONIO', 15).data
        b = self.solicitar('MATRIMONIO', 15).data
        self.assertNotEqual(a['evento'], b['evento'])  # las solicitudes coexisten
        total = a['monto_total']
        self.assertEqual(self.pagar(a['id'], total).status_code, status.HTTP_201_CREATED)
        r = self.pagar(b['id'], total)
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('ya está pagado', r.data['detail'])

    def test_cancelar_solicitud_cancela_su_evento(self):
        self.client.force_authenticate(self.secretario)
        a = self.solicitar('MATRIMONIO', 15).data
        r = self.client.delete(f"{RESERVAS}{a['id']}/")
        self.assertEqual(r.data['estado'], 'CANCELADA')
        self.assertEqual(EventoLiturgicoModel.objects.get(pk=a['evento']).estado, 'CANCELADO')

    def test_intencion_sobre_evento_del_personal_no_lo_oculta(self):
        self.client.force_authenticate(self.secretario)
        ev = self.client.post('/api/liturgia/eventos/', {
            'capilla': str(self.capilla.id), 'tipo_evento_capilla': oferta(self.capilla, 'MISA_SALUD'),
            'fecha_hora_inicio': self.hora(19).isoformat()}, format='json').data
        r = self.client.post(RESERVAS, {'evento': ev['id'], 'solicitante_nombre': 'x'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual([e['estado_pago'] for e in self.calendario()], ['SOLICITADA'])

    def test_feligres_solicita_web_y_ve_solo_lo_suyo(self):
        self.client.force_authenticate(self.secretario)
        ajena = self.solicitar().data
        self.client.force_authenticate(self.feligres)
        r = self.solicitar(h=10, solicitante_nombre='', origen='PRESENCIAL')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        self.assertEqual((r.data['origen'], r.data['usuario']), ('WEB', self.feligres.id))
        self.assertEqual([x['id'] for x in self.client.get(RESERVAS).data], [r.data['id']])
        self.assertEqual(self.client.get(f"{RESERVAS}{ajena['id']}/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.pagar(r.data['id'], '10').status_code, status.HTTP_403_FORBIDDEN)
        self.assertNotIn('saldo', (self.calendario() or [{}])[0])
        self.client.force_authenticate(self.vecino)
        self.assertEqual(self.client.get(RESERVAS).data, [])
        self.assertEqual(self.client.delete(f"{RESERVAS}{r.data['id']}/").status_code, status.HTTP_404_NOT_FOUND)

    def test_jurisdiccion_del_personal(self):
        self.client.force_authenticate(self.secretario)
        r = self.client.post(RESERVAS, {'capilla': str(self.otra.id), 'tipo_evento_capilla': oferta(self.otra, 'MISA_DIFUNTO'),
                                        'fecha_hora_inicio': self.hora(9).isoformat(), 'solicitante_nombre': 'x'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post(RESERVAS, {'solicitante_nombre': 'x'}, format='json').status_code, 400)


class MigracionReservasTests(TransactionTestCase):
    """Intención y solicitante de los eventos pasan a reservas; se puede revertir."""
    antes = [('liturgia', '0008_reservas_y_pagos')]
    despues = [('liturgia', '0010_evento_sin_intencion')]

    def migrar(self, destino):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(destino)
        return executor.loader.project_state(destino).apps

    def tearDown(self):
        self.migrar(self.despues)

    def test_mover_y_revertir(self):
        old = self.migrar(self.antes)
        Parroquia, Capilla = old.get_model('sacramentos', 'ParroquiaModel'), old.get_model('sacramentos', 'CapillaModel')
        Tipo, Oferta = old.get_model('liturgia', 'TipoEventoModel'), old.get_model('liturgia', 'TipoEventoCapillaModel')
        Evento = old.get_model('liturgia', 'EventoLiturgicoModel')
        capilla = Capilla.objects.create(nombre='C1', parroquia=Parroquia.objects.create(nombre='P', diocesis='D'))
        tipo = Tipo.objects.get_or_create(codigo='MISA_DIFUNTO', defaults={'nombre': 'MISA DE DIFUNTO', 'categoria': 'MISA'})[0]
        of = Oferta.objects.create(capilla=capilla, tipo_evento=tipo, precio=Decimal('120'))
        autor = User.objects.create(username='root')
        ahora = timezone.now()
        comun = {'capilla': capilla, 'tipo_evento_capilla': of, 'fecha_hora_inicio': ahora, 'fecha_hora_fin': ahora,
                 'registrado_por_id': autor.id}
        Evento.objects.create(titulo='EJEMPLO', intencion='POR X', solicitante='FAM X', observaciones='EVENTO DE EJEMPLO', **comun)
        Evento.objects.create(titulo='REAL', intencion='POR Y', **comun)
        Evento.objects.create(titulo='CANCELADO', solicitante='FAM Z', estado='CANCELADO', **comun)
        Evento.objects.create(titulo='SIN DATOS', **comun)

        new = self.migrar(self.despues)
        Reserva, Pago = new.get_model('liturgia', 'ReservaEventoModel'), new.get_model('liturgia', 'PagoReservaModel')
        datos = {r.evento.titulo: (r.estado, r.monto_total, r.solicitante_nombre) for r in Reserva.objects.select_related('evento')}
        self.assertEqual(datos, {'EJEMPLO': ('PAGADA', Decimal('120.00'), 'FAM X'), 'REAL': ('PAGADA', Decimal('0.00'), 'SIN NOMBRE'),
                                 'CANCELADO': ('CANCELADA', Decimal('120.00'), 'FAM Z')})
        self.assertEqual(list(Pago.objects.values_list('monto', 'metodo', 'nro_recibo')), [(Decimal('120.00'), 'EFECTIVO', 'MIGRACION')])

        old = self.migrar(self.antes)
        Evento = old.get_model('liturgia', 'EventoLiturgicoModel')
        self.assertEqual(dict(Evento.objects.values_list('titulo', 'intencion')),
                         {'EJEMPLO': 'POR X', 'REAL': 'POR Y', 'CANCELADO': '', 'SIN DATOS': ''})
        self.assertEqual(old.get_model('liturgia', 'ReservaEventoModel').objects.count(), 0)
