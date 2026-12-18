"""
Importa el libro diario 2026 del Santuario (Excel) a una capilla, en modo histórico:

    python manage.py importar_libro_diario --archivo <ruta.xlsx> --capilla "SANTUARIO JESÚS DEL GRAN PODER" [--simular]

- Misas (difunto, salud, fiesta, preste), bautismos y matrimonios: celebración + reserva PAGADA + pago EFECTIVO con el
  recibo del libro + ingreso contable (mismo caso de uso que un pago). Las intenciones de difunto/salud del mismo día y
  hora van a la misma celebración. Hora: la de la GLOSA; si no hay, la primera misa fija de ese día o una por defecto
  (observación 'HORA ESTIMADA (IMPORTACIÓN)'), evitando choques en los eventos exclusivos.
- Certificados, colectas, alcancías, donaciones, bendiciones, exequias, ventas: solo ingreso a su cuenta.
- GASTOS: egreso a la cuenta 2.x cuyo nombre coincide con el DETALLE.
- No valida horarios ni bloqueos (son históricos). Idempotente por legacy_source/legacy_ref ('<HOJA>!<fila>').
- Filas no interpretables: CSV junto al archivo (no se cargan). Al final compara por mes y cuenta con 'CUENTAS MENSUALES'.
"""
import csv
import re
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.contabilidad.adapters.secondary.repositories import DjangoContabilidadRepository
from apps.contabilidad.application.use_cases import IngresoDeReservaUseCase
from apps.contabilidad.domain.contabilidad import ContabilidadError, rango_mes
from apps.contabilidad.domain.libro_diario import (
    FUENTE, NOTA_HORA_ESTIMADA, cantidad, hora, hora_por_defecto, leer_fila, monto, normalizar,
)
from apps.contabilidad.models import CuentaContableModel, MovimientoContableModel
from apps.liturgia.models import (
    EventoLiturgicoModel, HorarioMisaModel, PagoReservaModel, ReservaEventoModel, TipoEventoCapillaModel,
)
from apps.sacramentos.models import CapillaModel

MESES = ('ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO', 'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE',
         'NOVIEMBRE', 'DICIEMBRE')
HOJA = re.compile(r'^(%s)\s*(\d{4})$' % '|'.join(MESES))
FILAS_VACIAS_PARA_CORTAR = 60
SOLICITANTE = 'LIBRO DIARIO 2026'


class FilaRechazada(Exception):
    pass


class Command(BaseCommand):
    help = 'Importa el libro diario en Excel (hojas ENERO..DICIEMBRE) a una capilla, en modo histórico.'

    def add_arguments(self, parser):
        parser.add_argument('--archivo', required=True)
        parser.add_argument('--capilla', required=True, help='Nombre de la capilla (sin importar tildes ni comillas)')
        parser.add_argument('--usuario', help='Usuario que figura como registrador (por defecto el primer superusuario)')
        parser.add_argument('--simular', action='store_true', help='Hace todo y lo revierte: solo informa')

    def handle(self, *args, archivo, capilla, usuario=None, simular=False, **opts):
        from openpyxl import load_workbook
        ruta = Path(archivo)
        if not ruta.exists():
            raise CommandError(f'No existe el archivo: {ruta}')
        self.capilla = self._capilla(capilla)
        User = get_user_model()
        self.usuario = (User.objects.filter(username=usuario).first() if usuario
                        else User.objects.filter(is_superuser=True).order_by('id').first())
        if not self.usuario:
            raise CommandError('No hay usuario registrador (use --usuario).')
        cuentas = list(CuentaContableModel.objects.all())
        self.cuentas = {(c.tipo, normalizar(c.nombre)): c for c in cuentas}
        self.codigos = {c.codigo: c for c in cuentas}
        # 'MISA DE PRESTE (PRESTES MAYORES)' también como 'misa de preste'
        self.por_nombre = {normalizar(n): c.codigo for c in cuentas for n in (c.nombre, c.nombre.split('(')[0])}
        self.ofertas = {o.tipo_evento.codigo: o for o in
                        TipoEventoCapillaModel.objects.select_related('tipo_evento').filter(capilla=self.capilla)}
        self.grilla = defaultdict(list)
        for h in HorarioMisaModel.objects.filter(capilla=self.capilla, estado='ACTIVO'):
            self.grilla[h.dia_semana].append(h)
        self.contabilidad = DjangoContabilidadRepository()
        self.ingreso_reserva = IngresoDeReservaUseCase(self.contabilidad)
        self.ya = set(MovimientoContableModel.objects.filter(legacy_source=FUENTE).values_list('legacy_ref', flat=True))
        self.ya |= set(ReservaEventoModel.objects.filter(legacy_source=FUENTE).values_list('legacy_ref', flat=True))
        self.n = defaultdict(int)
        self.rechazadas = []

        wb = load_workbook(ruta, data_only=True)
        self.formulas = load_workbook(ruta)  # para recalcular SUMIF sin valor guardado
        hojas = [(ws, int(HOJA.match(ws.title.strip().upper())[2])) for ws in wb.worksheets
                 if HOJA.match(ws.title.strip().upper())]
        filas = []
        for ws, anio in hojas:
            filas += self._leer(ws, anio)

        with transaction.atomic():
            self._importar(filas)
            for ws, anio in hojas:
                self._totales_escritos(ws, anio)
            diferencias = self._comparar(hojas)
            if simular:
                transaction.set_rollback(True)
        self._reporte(ruta, simular, diferencias)

    # ---------- lectura ----------
    def _capilla(self, nombre):
        clave = normalizar(nombre).replace(' ', '')
        hallados = [c for c in CapillaModel.objects.filter(legacy_source__isnull=True)
                    if normalizar(c.nombre).replace(' ', '') == clave]
        if len(hallados) != 1:
            raise CommandError(f'Capilla no encontrada o ambigua: {nombre!r} ({len(hallados)} coincidencias)')
        return hallados[0]

    def _leer(self, ws, anio):
        filas, vacias = [], 0
        for numero, valores in enumerate(ws.iter_rows(min_row=3, max_col=6, values_only=True), start=3):
            fila = leer_fila(ws.title, numero, valores)
            if fila is None:
                vacias += 1
                if vacias >= FILAS_VACIAS_PARA_CORTAR:
                    break
                continue
            vacias = 0
            self.n['filas_leidas'] += 1
            if fila.fecha and fila.fecha.year != anio:
                fila.errores.append(f'Fecha fuera del año de la hoja: {fila.fecha:%d/%m/%Y}')
            filas.append(fila)
        return filas

    # ---------- importación ----------
    def _importar(self, filas):
        eventos = []
        for f in filas:
            if f.ref in self.ya:
                self.n['ya_importadas'] += 1
                continue
            if f.errores:
                self._rechazar(f, '; '.join(f.errores))
                continue
            if f.tipo_evento:
                if f.tipo_evento not in self.ofertas:
                    self._rechazar(f, f'La capilla no ofrece {f.tipo_evento}')
                    continue
                eventos.append(f)
                continue
            tipo = 'INGRESO' if f.ingreso else 'EGRESO'
            cuenta = self.cuentas.get((tipo, f.detalle))
            if not cuenta:
                self._rechazar(f, f'Sin cuenta de {tipo.lower()} para el detalle {f.detalle_original!r}')
                continue
            self._en_fila(f, lambda f=f, cuenta=cuenta: self._movimiento(f, cuenta))

        # Celebraciones: las de varias intenciones (difunto/salud) del mismo día y hora comparten evento
        grupos = defaultdict(list)
        for f in eventos:
            inicio, estimada = self._inicio(f)
            varias = self.ofertas[f.tipo_evento].tipo_evento.admite_varias_intenciones
            grupos[(inicio, 'VARIAS') if varias else (inicio, f.ref)].append((f, estimada))
        for (inicio, clave), lote in sorted(grupos.items(), key=lambda g: (g[0][0], g[0][1])):
            self._celebracion(inicio, clave == 'VARIAS', lote)

    def _en_fila(self, f, accion):
        try:
            with transaction.atomic():
                accion()
        except (ContabilidadError, FilaRechazada) as exc:
            self._rechazar(f, str(exc))

    def _rechazar(self, f, motivo):
        self.rechazadas.append((f, motivo))

    def _mes_abierto(self, fecha):
        if self.contabilidad.mes_cerrado(self.capilla.id, fecha):
            raise FilaRechazada(f'El mes {fecha:%m/%Y} está cerrado')

    def _movimiento(self, f, cuenta):
        self._mes_abierto(f.fecha)
        MovimientoContableModel.objects.create(
            capilla=self.capilla, cuenta=cuenta, tipo=cuenta.tipo, fecha=f.fecha, monto=f.ingreso or f.gasto,
            detalle=cuenta.nombre, glosa=f.glosa.upper()[:300], nro_comprobante=f.recibo.upper()[:100],
            origen='IMPORTACION', registrado_por=self.usuario, legacy_source=FUENTE, legacy_ref=f.ref)
        self.n['ingresos_simples' if cuenta.tipo == 'INGRESO' else 'egresos'] += 1

    def _inicio(self, f):
        """(inicio aware, ¿hora estimada?)."""
        h = hora(f.glosa)
        if h:
            return timezone.make_aware(datetime.combine(f.fecha, h)), False
        fijas = sorted(self.grilla.get(f.fecha.weekday(), []), key=lambda x: x.hora)
        h = fijas[0].hora if fijas else hora_por_defecto(f.tipo_evento, f.ingreso)
        return timezone.make_aware(datetime.combine(f.fecha, h)), True

    def _libre(self, inicio, duracion):
        """Primer horario sin otro evento en la capilla, desde `inicio`, de hora en hora hasta las 20:00."""
        candidato = inicio
        while candidato.hour <= 20:
            fin = candidato + timedelta(minutes=duracion)
            if not EventoLiturgicoModel.objects.filter(capilla=self.capilla, fecha_hora_inicio__lt=fin,
                                                       fecha_hora_fin__gt=candidato).exclude(estado='CANCELADO').exists():
                return candidato
            candidato += timedelta(hours=1)
        return inicio

    def _celebracion(self, inicio, varias, lote):
        codigos = [f.tipo_evento for f, _ in lote]
        oferta = self.ofertas['MISA_DIFUNTO' if 'MISA_DIFUNTO' in codigos else codigos[0]]
        duracion = oferta.duracion_efectiva
        estimada = all(e for _, e in lote)
        if not varias and estimada:
            inicio = self._libre(inicio, duracion)
        evento = None
        if varias:
            evento = (EventoLiturgicoModel.objects.filter(capilla=self.capilla, fecha_hora_inicio=inicio, legacy_source=FUENTE,
                                                          tipo_evento_capilla__tipo_evento__admite_varias_intenciones=True)
                      .exclude(estado='CANCELADO').first())
        if evento is None:
            fin = inicio + timedelta(minutes=duracion)
            evento = EventoLiturgicoModel.objects.create(
                capilla=self.capilla, tipo_evento_capilla=oferta, titulo=oferta.tipo_evento.nombre,
                fecha_hora_inicio=inicio, duracion_minutos=duracion, fecha_hora_fin=fin,
                estado='CELEBRADO' if fin <= timezone.now() else 'PROGRAMADO',
                observaciones=NOTA_HORA_ESTIMADA if estimada else '', registrado_por=self.usuario,
                legacy_source=FUENTE, legacy_ref=lote[0][0].ref)
            self.n['eventos'] += 1
            self.n['horas_estimadas'] += int(estimada)
        for f, _ in lote:
            self._en_fila(f, lambda f=f: self._reserva(evento, f))

    def _reserva(self, evento, f):
        self._mes_abierto(f.fecha)
        oferta = self.ofertas[f.tipo_evento]
        obs = f'IMPORTADO DEL LIBRO DIARIO ({f.ref}).' + (f' GLOSA: {f.glosa.upper()}' if f.glosa else '')
        r = ReservaEventoModel.objects.create(
            evento=evento, tipo_evento_capilla=oferta, solicitante_nombre=SOLICITANTE, cantidad=cantidad(f.ingreso, oferta.precio),
            monto_total=f.ingreso, estado='PAGADA', origen='PRESENCIAL', registrado_por=self.usuario,
            observaciones=obs[:1000], legacy_source=FUENTE, legacy_ref=f.ref)
        PagoReservaModel.objects.create(reserva=r, monto=f.ingreso, fecha=f.fecha, metodo='EFECTIVO',
                                        nro_recibo=f.recibo.upper()[:50], registrado_por=self.usuario,
                                        legacy_source=FUENTE, legacy_ref=f.ref)
        mov = self.ingreso_reserva.registrar(r.pk)
        MovimientoContableModel.objects.filter(pk=mov).update(glosa=f.glosa.upper()[:300], legacy_source=FUENTE, legacy_ref=f.ref)
        self.n['reservas'] += 1
        self.n['ingresos_de_reservas'] += 1

    def _totales_escritos(self, ws, anio):
        """
        Cuentas del bloque CUENTAS MENSUALES con el total escrito a mano (sin fórmula y sin filas en el diario de
        ese mes, ej. ALCANCÍAS): un movimiento por ese total con fecha del último día del mes (legacy_ref '<HOJA>!K<fila>').
        """
        wf = self.formulas[ws.title]
        mes = MESES.index(HOJA.match(ws.title.strip().upper())[1]) + 1
        fecha = min(rango_mes(anio, mes)[1], timezone.localdate())
        for r in range(5, 61):
            escrito = wf.cell(r, 11).value
            codigo = str(ws.cell(r, 9).value or '').strip()
            if codigo not in self.codigos:
                codigo = self.por_nombre.get(normalizar(ws.cell(r, 10).value), '')
            importe = monto(escrito) if isinstance(escrito, (int, float)) else None
            ref = f'{ws.title}!K{r}'
            if not codigo or not importe or importe <= 0 or ref in self.ya:
                continue
            cuenta = self.codigos[codigo]
            # Si la cuenta tiene filas en el diario de ese mes, el número escrito es su total: no se duplica
            if MovimientoContableModel.objects.filter(legacy_source=FUENTE, legacy_ref__startswith=f'{ws.title}!',
                                                      cuenta=cuenta).exists():
                continue
            try:
                with transaction.atomic():
                    self._mes_abierto(fecha)
                    MovimientoContableModel.objects.create(
                        capilla=self.capilla, cuenta=cuenta, tipo=cuenta.tipo, fecha=fecha, monto=importe,
                        detalle=cuenta.nombre, glosa='TOTAL DEL MES ESCRITO EN CUENTAS MENSUALES', origen='IMPORTACION',
                        registrado_por=self.usuario, legacy_source=FUENTE, legacy_ref=ref)
                    self.n['totales_mensuales_escritos'] += 1
            except FilaRechazada as exc:
                self.stderr.write(f'{ref}: {exc}')

    # ---------- comparación y reporte ----------
    def _comparar(self, hojas):
        """Por hoja y cuenta: total del bloque 'CUENTAS MENSUALES' del Excel vs. lo importado de esa hoja."""
        diferencias = []
        for ws, _ in hojas:
            excel = {}
            wf = self.formulas[ws.title]
            for r in range(5, 61):
                # Solo ENERO trae el código; las demás hojas, el nombre de la cuenta
                codigo = str(ws.cell(r, 9).value or '').strip()
                if codigo not in self.codigos:
                    codigo = self.por_nombre.get(normalizar(ws.cell(r, 10).value), '')
                if codigo:
                    excel[codigo] = self._valor_excel(ws, wf, r)
            importado = dict(MovimientoContableModel.objects
                             .filter(legacy_source=FUENTE, legacy_ref__startswith=f'{ws.title}!', estado='VALIDO')
                             .values_list('cuenta__codigo').annotate(t=Sum('monto')).values_list('cuenta__codigo', 't'))
            for codigo in sorted(set(excel) | set(importado), key=lambda c: tuple(int(p) for p in c.split('.'))):
                e, m = excel.get(codigo, Decimal('0')), importado.get(codigo, Decimal('0'))
                if e != m:
                    diferencias.append((ws.title, codigo, self.codigos[codigo].nombre, e, m, m - e))
        return diferencias

    def _valor_excel(self, ws, wf, r):
        """Valor de K<r>: el guardado por Excel; si no lo hay, se recalcula el SUMIF(B, J<r>, E|F) del libro."""
        guardado, formula = ws.cell(r, 11).value, wf.cell(r, 11).value
        if guardado is not None or not str(formula or '').upper().startswith('=SUMIF'):
            return monto(guardado) or Decimal('0')
        columna = 5 if '$E$' in formula.upper() else 6
        criterio = str(ws.cell(r, 10).value or '').lower()
        total = Decimal('0')
        for b, _, _, e, f in ws.iter_rows(min_row=4, max_row=500, min_col=2, max_col=6, values_only=True):
            if str(b or '').lower() == criterio:
                total += monto(e if columna == 5 else f) or Decimal('0')
        return total

    def _reporte(self, ruta, simular, diferencias):
        csv_ruta = ruta.with_name(f'{ruta.stem} - rechazadas{" (simulacion)" if simular else ""}.csv')
        with open(csv_ruta, 'w', newline='', encoding='utf-8-sig') as fh:
            w = csv.writer(fh)
            w.writerow(['HOJA', 'FILA', 'FECHA', 'DETALLE', 'GLOSA', 'N° REC/FAC', 'INGRESO', 'GASTOS', 'MOTIVO'])
            for f, motivo in self.rechazadas:
                w.writerow([f.hoja, f.numero, f.fecha or '', f.detalle_original, f.glosa, f.recibo, f.ingreso or '', f.gasto or '', motivo])
        titulo = 'SIMULACIÓN (nada se guardó)' if simular else 'IMPORTACIÓN REALIZADA'
        self.stdout.write(f'== {titulo}: {self.capilla.nombre} ==')
        for clave in ('filas_leidas', 'ya_importadas', 'eventos', 'horas_estimadas', 'reservas', 'ingresos_de_reservas',
                      'ingresos_simples', 'totales_mensuales_escritos', 'egresos'):
            self.stdout.write(f'{clave.replace("_", " ")}: {self.n[clave]}')
        self.stdout.write(f'rechazadas: {len(self.rechazadas)} (detalle en {csv_ruta})')
        motivos = defaultdict(int)
        for _, m in self.rechazadas:
            motivos[m.split(':')[0]] += 1
        for m, c in sorted(motivos.items(), key=lambda x: -x[1]):
            self.stdout.write(f'  {c} x {m}')
        self.stdout.write(f'Diferencias contra CUENTAS MENSUALES del Excel: {len(diferencias)}')
        for hoja, codigo, nombre, e, m, d in diferencias:
            self.stdout.write(f'  {hoja:<16} {codigo:<7} {nombre[:38]:<38} excel {e:>10} importado {m:>10} dif {d:>10}')
