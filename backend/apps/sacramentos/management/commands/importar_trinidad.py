"""
Importa el backup MySQL del sistema anterior de la parroquia a su sede:

    python manage.py importar_trinidad --archivo <backup.sql> --capilla "SANTÍSIMA TRINIDAD" [--simular]

- Bautismos, confirmaciones y matrimonios con titulares, padres, padrinos, testigos, celebrante, registro civil y notas.
- Las copias de una partida (mismo libro, folio, partida y titular) se unen y se conservan las notas de todas.
- No se cargan (apartadas.csv): sin libro/folio/partida, mismo asiento con titulares distintos, o fecha de relleno.
- Datos dudosos: se cargan con 'REVISAR: ...' en la nota interna, que no se imprime en el certificado (revisar.csv).
- Sacerdotes: usa los ya registrados (mismo nombre, variante o error de tipeo) y crea los que faltan (sacerdotes.csv).
- Todo o nada (una transacción). Idempotente por legacy_source/legacy_ref. --simular hace todo y lo revierte.
"""
import csv
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from statistics import median_low

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.sacramentos.adapters.secondary.models import (
    CapillaModel, LibroSacramentalModel, PartidaBaseModel, PartidaBautismoModel, PartidaConfirmacionModel,
    PartidaMatrimonioModel, PersonaModel, SacerdoteParroquiaModel,
)
from apps.sacramentos.adapters.secondary.sacerdotes import enlazar_segun_partidas
from apps.sacramentos.domain.importacion_trinidad import (
    ALIAS_SACERDOTES, buscar_sacerdote, clave, leer_tablas, limpiar, nombre_sacerdote, numero_libro, separar_apellidos,
    separar_nombre,
)

LOTE = 5000
FECHA_RELLENO = '2024-10-10'  # libro 74 de bautismos (1972-1973)
EDAD_MINIMA = {'BAUTISMO': 0, 'CONFIRMACION': 5, 'MATRIMONIO': 12}
SACRAMENTOS = (  # tabla, prefijo de sus columnas, tipo en Confé, columnas de los titulares
    ('marriages', 'marriage', 'MATRIMONIO', ('man_person_id', 'woman_person_id')),
    ('confirmations', 'confirmation', 'CONFIRMACION', ('person_id',)),
    ('baptisms', 'baptism', 'BAUTISMO', ('person_id',)),
)


class Command(BaseCommand):
    help = 'Importa el backup MySQL del sistema anterior de la Parroquia Santísima Trinidad a una capilla.'

    def add_arguments(self, parser):
        parser.add_argument('--archivo', required=True)
        parser.add_argument('--capilla', required=True, help='Nombre de la capilla (sin importar tildes ni comillas)')
        parser.add_argument('--usuario', help='Usuario que figura como registrador (por defecto el primer superusuario)')
        parser.add_argument('--simular', action='store_true', help='Hace todo y lo revierte: solo informa')

    def handle(self, *args, archivo, capilla, usuario=None, simular=False, **opts):
        ruta = Path(archivo)
        if not ruta.exists():
            raise CommandError(f'No existe el archivo: {ruta}')
        capillas = [c for c in CapillaModel.objects.all() if clave(c.nombre) == clave(capilla)]
        if len(capillas) != 1:
            raise CommandError(f'Se esperaba una capilla "{capilla}" y hay {len(capillas)}.')
        self.capilla = capillas[0]
        User = get_user_model()
        self.usuario = (User.objects.filter(username=usuario).first() if usuario
                        else User.objects.filter(is_superuser=True).order_by('id').first())
        if not self.usuario:
            raise CommandError('No hay usuario registrador (use --usuario).')

        self.stdout.write('Leyendo el backup...')
        datos = leer_tablas(ruta.read_text(encoding='utf-8'), ['persons', *(s[0] for s in SACRAMENTOS)])
        self.fuentes = {p['id']: p for p in datos['persons']}
        self.n, self.personas = Counter(), []
        self.apartadas, self.revisar, self.cruce = [], [], {}
        self.sacerdotes = {}
        for p in PersonaModel.objects.filter(tipo_persona='SACERDOTE').exclude(estado='INACTIVO').order_by('created_at'):
            self.sacerdotes.setdefault(clave(nombre_sacerdote(str(p)) or str(p)), p)
        self.ya_registrados = set(self.sacerdotes)

        with transaction.atomic():
            self._preparar_sacerdotes(datos)
            for tabla, prefijo, tipo, titulares in SACRAMENTOS:
                self._importar(datos[tabla], prefijo, tipo, titulares)
            # Los sacerdotes nuevos quedan en la parroquia de sus partidas: si no, no se podrían elegir
            enlazar_segun_partidas(PartidaBaseModel, SacerdoteParroquiaModel)
            if simular:
                transaction.set_rollback(True)
        self._informar(ruta.parent, simular)

    # ------------------------------------------------------------ sacerdotes
    def _preparar_sacerdotes(self, datos):
        """Resuelve cada nombre una vez, del más usado al menos usado: los errores de tipeo van al nombre frecuente."""
        usos = Counter()
        for tabla, *_ in SACRAMENTOS:
            usos.update(n for r in datos[tabla] if (n := nombre_sacerdote(r['parish_priest'])))
        nuevos = []
        for nombre, veces in usos.most_common():
            buscado = ALIAS_SACERDOTES.get(clave(nombre), nombre)
            encontrada, motivo = buscar_sacerdote(buscado, self.sacerdotes)
            if motivo in ('IGUAL', 'TIPEO'):
                persona = self.sacerdotes[encontrada]
                accion = 'YA REGISTRADO' if encontrada in self.ya_registrados else 'NUEVO'
            else:
                nombres, paterno, materno = separar_nombre(buscado)
                persona = self._persona(nombres, paterno, materno, 'SACERDOTE', 'st_sacerdote', clave(buscado)[:80],
                                        sexo='M', estado_civil='CONSAGRADO')
                self.sacerdotes[clave(buscado)] = persona
                nuevos.append(persona)
                accion = 'NUEVO'
            self.cruce[nombre] = (persona, veces, accion, 'VARIANTE' if buscado != nombre else motivo or '',
                                  encontrada if motivo == 'POSIBLE' else '')
        PersonaModel.objects.bulk_create([p for p in nuevos if p._state.adding])

    def _sacerdote(self, texto):
        nombre = nombre_sacerdote(texto)
        return self.cruce[nombre][0] if nombre else None

    # ------------------------------------------------------------ personas
    def _persona(self, nombres, paterno, materno, tipo, fuente, ref, **extra):
        existente = PersonaModel.objects.filter(legacy_source=fuente, legacy_ref=ref).first() if tipo == 'SACERDOTE' else None
        return existente or PersonaModel(
            nombres=nombres[:100], apellido_paterno=paterno[:100], apellido_materno=materno and materno[:100],
            tipo_persona=tipo, legacy_source=fuente, legacy_ref=ref, **extra)

    def _libre(self, texto, tipo, fuente, ref, apellidos=()):
        """Persona escrita como texto en la partida (padre, padrino, testigo)."""
        partes = separar_nombre(texto, apellidos)
        if not partes:
            return None
        persona = self._persona(*partes, tipo, fuente, ref)
        self.personas.append(persona)
        return persona

    def _titular(self, copias, columna, fecha, tipo, civil=None):
        fuentes = [self.fuentes[r[columna]] for r in copias]
        paterno, materno = separar_apellidos(_dato(fuentes, 'last_name'))
        nacimiento = next((f['birth_date'] for f in fuentes if _nacimiento_posible(f['birth_date'], fecha, tipo)), None)
        if columna in ('man_person_id', 'woman_person_id'):
            sexo = 'M' if columna == 'man_person_id' else 'F'
        else:  # en las cargas posteriores casi todos figuran como varón: no es un dato
            sexo = {'Masculino': 'M', 'Femenino': 'F'}[fuentes[0]['gender']] if copias[0]['row_old'] == '1' else None
        persona = self._persona(
            _dato(fuentes, 'first_name') or 'SIN NOMBRE', paterno or 'SIN APELLIDO', materno, 'FIEL',
            'st_persona', fuentes[0]['id'], fecha_nacimiento=nacimiento and date.fromisoformat(nacimiento), sexo=sexo,
            lugar_nacimiento=(_dato(fuentes, 'birth_country') or '')[:150] or None, **(civil or {}))
        self.personas.append(persona)
        padres = [self._libre(_dato(fuentes, c), 'PADRE_MADRE', f'st_{rol}', fuentes[0]['id'], (paterno, materno))
                  for c, rol in (('father', 'padre'), ('mather', 'madre'))]
        return persona, *padres

    # ------------------------------------------------------------ partidas
    def _importar(self, filas, prefijo, tipo, titulares):
        fuente = f'st_{tipo.lower()}'
        ya = set(PartidaBaseModel.objects.filter(legacy_source=fuente).values_list('legacy_ref', flat=True))
        grupos, asientos, anios = defaultdict(list), defaultdict(set), defaultdict(list)
        # La copia vigente más antigua representa a la partida
        for r in sorted(filas, key=lambda r: (r['voided'], int(r['id']))):
            libro = numero_libro(r[f'{prefijo}_book'])
            asiento = (libro, limpiar(r[f'{prefijo}_page']), limpiar(r[f'{prefijo}_item']))
            if tipo == 'BAUTISMO' and libro == '18' and r['baptism_date'][:4] == '1974':
                r['fecha_original'], r['baptism_date'] = r['baptism_date'], '1954' + r['baptism_date'][4:]
            if None in asiento:
                self._apartar(tipo, r, asiento, titulares, 'SIN LIBRO, FOLIO O PARTIDA')
                continue
            quien = tuple((clave(self.fuentes[r[c]]['first_name']), clave(self.fuentes[r[c]]['last_name']))
                          for c in titulares)
            grupos[asiento, quien].append(r)
            asientos[asiento].add(quien)
            anios[libro].append(int(r[f'{prefijo}_date'][:4]))
        periodo = {libro: median_low(v) for libro, v in anios.items() if len(v) >= 20}

        existentes = {lb.numero_libro: lb for lb in
                      LibroSacramentalModel.objects.filter(capilla=self.capilla, tipo_sacramento=tipo)}
        ocupados = set(PartidaBaseModel.objects.filter(libro__in=existentes.values()).exclude(legacy_source=fuente)
                       .values_list('libro__numero_libro', 'numero_folio', 'numero_partida'))
        libros, partidas, detalles, self.personas = {}, [], [], []
        for (asiento, _), copias in grupos.items():
            r = copias[0]
            fecha = r[f'{prefijo}_date']
            motivo = ('MISMO ASIENTO CON TITULARES DISTINTOS' if len(asientos[asiento]) > 1
                      else 'FECHA DE RELLENO' if tipo == 'BAUTISMO' and fecha == FECHA_RELLENO
                      else 'ASIENTO YA REGISTRADO EN CONFÉ' if asiento in ocupados else None)
            if motivo:
                for c in copias:
                    self._apartar(tipo, c, asiento, titulares, motivo)
                continue
            self.n[tipo, 'copias unidas'] += len(copias) - 1
            if r['id'] in ya:
                self.n[tipo, 'ya importadas'] += 1
                continue

            dudas = []
            if r.get('fecha_original'):
                dudas.append(f"EL ORIGEN DICE {r['fecha_original']}; SE CARGÓ 1954 POR EL PERIODO DEL LIBRO")
            if len({c[f'{prefijo}_date'] for c in copias}) > 1:
                dudas.append('COPIAS CON FECHA DISTINTA: ' + ', '.join(sorted({c[f'{prefijo}_date'] for c in copias})))
            if asiento[0] in periodo and tipo == 'BAUTISMO' and abs(int(fecha[:4]) - periodo[asiento[0]]) > 5:
                dudas.append('FECHA FUERA DEL PERIODO DEL LIBRO')
            if any(not limpiar(self.fuentes[r[c]][x]) for c in titulares for x in ('first_name', 'last_name')):
                dudas.append('TITULAR SIN NOMBRE O APELLIDO')
            if dudas:
                self.revisar.append(self._fila(tipo, r, asiento, titulares, '; '.join(dudas)))

            libro = libros.get(asiento[0]) or existentes.get(asiento[0])
            if not libro:
                libro = libros[asiento[0]] = LibroSacramentalModel(
                    capilla=self.capilla, tipo_sacramento=tipo, numero_libro=asiento[0], fecha_apertura=date.max)
            if asiento[0] in libros and (asiento[0] not in periodo or abs(int(fecha[:4]) - periodo[asiento[0]]) <= 5):
                libro.fecha_apertura = min(libro.fecha_apertura, date.fromisoformat(fecha))

            interna = [f'REVISAR: {d}' for d in dudas]
            if r['voided'] == '1':
                interna.append(f"ANULADA EN EL SISTEMA ANTERIOR: {limpiar(r['voided_justification']) or 'SIN MOTIVO'}")
            partida = PartidaBaseModel(
                libro=libro, numero_folio=asiento[1], numero_partida=asiento[2],
                fecha_sacramento=date.fromisoformat(fecha), registrado_por=self.usuario,
                sacerdote_celebrante=next((s for c in copias if (s := self._sacerdote(c['parish_priest']))), None),
                observaciones=_notas(copias), estado_partida='ANULADA' if r['voided'] == '1' else 'ACTIVA',
                legacy_source=fuente, legacy_ref=r['id'])
            detalles.append(getattr(self, f'_{tipo.lower()}')(partida, copias, fecha, interna))
            partida.nota_interna = '\n'.join(interna) or None
            partidas.append(partida)
            self.n[tipo, 'cargadas'] += 1

        LibroSacramentalModel.objects.bulk_create(libros.values())
        PersonaModel.objects.bulk_create(self.personas, batch_size=LOTE)
        PartidaBaseModel.objects.bulk_create(partidas, batch_size=LOTE)
        if detalles:
            type(detalles[0]).objects.bulk_create(detalles, batch_size=LOTE)
        self.n[tipo, 'libros nuevos'] = len(libros)
        self.n[tipo, 'personas nuevas'] = len(self.personas)

    def _bautismo(self, partida, copias, fecha, interna):
        civil = _registro_civil(copias)
        bautizado, padre, madre = self._titular(copias, 'person_id', fecha, 'BAUTISMO', civil)
        padrino, madrina = self._padrinos(copias, 'bautismo')
        tercero = _dato(copias, 'god_parent_three')
        if tercero:
            interna.append(f'TERCER PADRINO: {tercero}')
        return PartidaBautismoModel(partida=partida, bautizado=bautizado, padre=padre, madre=madre,
                                    padrino=padrino, madrina=madrina)

    def _confirmacion(self, partida, copias, fecha, interna):
        confirmado, padre, madre = self._titular(copias, 'person_id', fecha, 'CONFIRMACION')
        padrino, madrina = self._padrinos(copias, 'confirmacion')
        return PartidaConfirmacionModel(partida=partida, confirmado=confirmado, padre=padre, madre=madre,
                                        padrino=padrino, madrina=madrina)

    def _matrimonio(self, partida, copias, fecha, interna):
        novio, padre_novio, madre_novio = self._titular(copias, 'man_person_id', fecha, 'MATRIMONIO')
        novia, padre_novia, madre_novia = self._titular(copias, 'woman_person_id', fecha, 'MATRIMONIO')
        testigos = [self._libre(_dato(copias, f'presence_witnesses_{n}'), 'TESTIGO', f'st_testigo_{n}', copias[0]['id'])
                    for n in ('one', 'two')]
        informacion = [t for n in ('one', 'two') if (t := _dato(copias, f'information_witnesses_{n}'))]
        if informacion:
            interna.append('TESTIGOS DE INFORMACIÓN: ' + ' Y '.join(informacion))
        for lado, quien in (('man', 'NOVIO'), ('woman', 'NOVIA')):
            libro, folio, numero = (_con_numero(copias, f'{lado}_baptism_{c}') for c in ('book', 'page', 'item'))
            if libro and folio and numero:
                interna.append(f'BAUTISMO {quien}: LIBRO {libro}, FOLIO {folio}, PARTIDA {numero}')
        folio_civil = _con_numero(copias, 'certificate_folder')
        if folio_civil:
            interna.append(f'REGISTRO CIVIL, FOLIO: {folio_civil}')
        return PartidaMatrimonioModel(
            partida=partida, novio=novio, novia=novia, padre_novio=padre_novio, madre_novio=madre_novio,
            padre_novia=padre_novia, madre_novia=madre_novia, testigo_1=testigos[0], testigo_2=testigos[1],
            **_registro_civil(copias))

    def _padrinos(self, copias, sacramento):
        return [self._libre(_dato(copias, f'god_parent_{n}'), 'PADRINO_MADRINA', f'st_{sacramento}_{rol}', copias[0]['id'])
                for n, rol in (('one', 'padrino'), ('two', 'madrina'))]

    # ------------------------------------------------------------ informes
    def _fila(self, tipo, r, asiento, titulares, motivo):
        nombres = ' Y '.join(f"{self.fuentes[r[c]]['first_name']} {self.fuentes[r[c]]['last_name']}" for c in titulares)
        fecha = next(r[k] for k in ('baptism_date', 'confirmation_date', 'marriage_date')
                     if tipo == {'b': 'BAUTISMO', 'c': 'CONFIRMACION', 'm': 'MATRIMONIO'}[k[0]] and k in r)
        return [tipo, r['id'], *(a or '' for a in asiento), fecha, nombres, motivo]

    def _apartar(self, tipo, r, asiento, titulares, motivo):
        self.n[tipo, 'apartadas'] += 1
        self.n[tipo, f'  {motivo.lower()}'] += 1
        self.apartadas.append(self._fila(tipo, r, asiento, titulares, motivo))

    def _informar(self, carpeta, simular):
        for (tipo, dato), cantidad in sorted(self.n.items()):
            self.stdout.write(f'{tipo:13} {dato:42} {cantidad:>8}')
        acciones = Counter(c[2] for c in self.cruce.values())
        nuevos = {id(c[0]) for c in self.cruce.values() if c[2] == 'NUEVO'}
        self.stdout.write(f"SACERDOTES: {acciones['YA REGISTRADO']} nombres ya registrados en Confé, {len(nuevos)} "
                          f"personas nuevas, {sum(c[3] == 'POSIBLE' for c in self.cruce.values())} por confirmar")
        self.stdout.write(f'PARTIDAS POR REVISAR: {len(self.revisar)}')
        cabecera = ['sacramento', 'id_origen', 'libro', 'folio', 'partida', 'fecha', 'titular', 'motivo']
        cruce = [[n, veces, accion, motivo, str(p), posible]
                 for n, (p, veces, accion, motivo, posible) in self.cruce.items()]
        for nombre, columnas, filas in (
                ('trinidad_apartadas.csv', cabecera, self.apartadas), ('trinidad_revisar.csv', cabecera, self.revisar),
                ('trinidad_sacerdotes.csv', ['origen', 'partidas', 'accion', 'coincidencia', 'sacerdote', 'parecido_a'], cruce)):
            with open(carpeta / nombre, 'w', newline='', encoding='utf-8-sig') as f:
                csv.writer(f, delimiter=';').writerows([columnas, *filas])
        self.stdout.write(f'Informes en {carpeta}')
        self.stdout.write(self.style.WARNING('SIMULACIÓN: no se guardó nada.') if simular
                          else self.style.SUCCESS('Importación guardada.'))


def _dato(copias, columna):
    """Primer valor real entre las copias."""
    return next((v for c in copias if (v := limpiar(c[columna]))), None)


def _con_numero(copias, columna):
    return next((v for c in copias if (v := limpiar(c[columna])) and any(ch.isdigit() for ch in v)), None)


def _registro_civil(copias):
    return {f'reg_civil_{destino}': (_con_numero(copias, f'certificate_{origen}') or '')[:50] or None
            for destino, origen in (('oficialia', 'officialdom'), ('libro', 'book'), ('partida', 'item'))}


def _nacimiento_posible(nacimiento, fecha, tipo):
    return bool(nacimiento) and nacimiento <= fecha and EDAD_MINIMA[tipo] <= int(fecha[:4]) - int(nacimiento[:4]) < 100


def _notas(copias):
    """Notas de todas las copias, sin repetir; incluye las que se escribieron en el campo del sacerdote."""
    notas = {}
    for c in copias:
        for texto in (limpiar(c['observation']), limpiar(c['parish_priest'])):
            if texto and (texto != limpiar(c['parish_priest']) or not nombre_sacerdote(texto)):
                notas.setdefault(clave(texto), texto)
    return '\n'.join(notas.values()) or None
