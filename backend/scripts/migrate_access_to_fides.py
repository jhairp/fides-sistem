import argparse
import difflib
import os
import re
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.db import connection, transaction  # noqa: E402

from apps.liturgia.adapters.secondary.repositories import ofrecer_tipos_comunes  # noqa: E402
from apps.sacramentos.models import (  # noqa: E402
    CapillaModel,
    LibroSacramentalModel,
    NotaMarginalModel,
    ParroquiaModel,
    PartidaBaseModel,
    PartidaBautismoModel,
    PartidaMatrimonioModel,
    PersonaModel,
)


DEFAULT_CAPILLA = 'SANTUARIO "JESÚS DEL GRAN PODER"'
NULLISH = {
    "",
    "NINGUNO",
    "NINUGNO",
    "NINGUNA",
    "NN",
    "N/N",
    "SIN DATOS",
    "S/D",
    "NO",
    "NULL",
}

# Unificación de parroquias externas de Access (tabParroquias.parRegistro).
# Valor de 6 dígitos = otro parRegistro que se conserva; otro texto = nombre de
# una capilla real del seed. ponytail: lista revisada a mano con Jhair; agregar aquí nuevos casos.
CAPILLAS_UNIFICADAS = {
    "000026": DEFAULT_CAPILLA,  # SANTUARIO " JESUS DEL GRAN PODER "
    "000136": DEFAULT_CAPILLA,  # JESUS DEL GRAN PODER
    "000146": DEFAULT_CAPILLA,  # GRAN PODER
    "000013": "SANTÍSIMA TRINIDAD",
    "000099": "000100",  # SATIAGO DE GUAQUI -> SANTIAGO DE GUAQUI
    "000284": "000100",  # APOSTOL SANTIAGO DE GUAQUI
    "000012": "000123",  # BAS. CATE. METR. -> CATEDRAL METROPOLITANA NTRA. SRA. DE LA PAZ
    "000071": "000041",  # "VIRGEN DE LA CANDELARIA" COLLPANI
    "000124": "000102",  # TIHUANACU -> TIWANACU
    "000141": "000102",  # SAN PEDRO TIAHUANACU
    "000077": "000277",  # COPACABANA -> BASILICA DE COPACABANA
    "000132": "000277",  # SANTUARIO DE COPACABANA
    "000193": "SANTA RITA",
    "000051": "SEÑOR DE EXALTACIÓN",  # SEÑOR DE LA EXALTACIÓN - GARITA DE LIMA
    # Pueblo -> su parroquia patronal.
    "000134": "000100",  # GUAQUI -> SANTIAGO DE GUAQUI
    "000069": "000042",  # ACHACACHI -> SAN PEDRO DE ACHACACHI
    "000096": "000097",  # AYGACHI -> NUESTRA SEÑORA DE CONCEPCIÓN - AYGACHI
    "000080": "000075",  # ACHOCALLA -> APOSTOL SANTIAGO - ACHOCALLA
    "000208": "000075",  # SANTIAGO DE ACHOCALLA
    "000283": "000092",  # MUNAYPATA -> APOSTOL SANTIAGO - MUNAYPATA
    "000059": "000004",  # LA MERCED -> NUESTRA SEÑORA DE LA MERCED
    "000108": "000061",  # PUCARANI -> SAN JOSE DE PUCARANI
    "000043": "000133",  # LAMBATE -> APOSTOL SANTIAGO DE LAMBATE
    "000178": "000068",  # ESCOMA -> SAN JOSE DE ESCOMA
    "000090": "000081",  # SAPAHAQUI -> SAN JOSE DE SAPAHAQUI
    "000062": "000211",  # CORIPATA -> SANTIAGO DE CORIPATA
    "000086": "000200",  # ANCORAIMES -> SANTIAGO DE ANCORAIMES
    "000250": "000278",  # ACHIRI -> SANTIAGO DE ACHIRI
    "000183": "000095",  # ITALAQUE -> SAN MIGUEL DE ITALAQUE
    "000104": "000205",  # MOCOMOCO -> SAN PEDRO DE MOCOMOCO
    "000161": "000214",  # TIQUINA -> SAN PEDRO DE TIQUINA
    "000074": "000182",  # SICA SICA -> SAN PEDRO DE SICA SICA
    "000073": "000194",  # LURIBAY -> SAN PEDRO DE LURIBAY
    "000210": "000271",  # ARACA -> SAN MARCOS DE ARACA
    "000038": "000158",  # UMALA -> SAN FRANCISCO DE UMALA
    "000157": "000158",  # UMALA - COROCORO
    "000066": "000306",  # TOPOHOCO - COROCORO -> SAN ANDRES DE TOPOHOCO
    "000254": "000273",  # COMBAYA -> SAN FRANCISCO DE COMBAYA
    "000119": "000101",  # TARACO -> SANTA ROSA DE TARACO
    "000036": "000301",  # MECAPACA -> EL SALVADOR - MECAPACA
    "000115": "000219",  # PALCA -> NUESTRA SEÑORA DE LA ASUNCION - PALCA
    "000177": "000231",  # IRUPANA -> SANTIAGO APOSTOL DE IRUPANA
    "000112": "000163",  # SORATA -> SANTA MARIA MAGDALENA DE SORATA
}
# Entradas de tabParroquias que no son parroquias (NINGUNA, SIN PARROQUIA, SIN DATOS).
CAPILLAS_DESCARTADAS = {"000029", "000028", "000131"}
NOMBRES_SIN_PARROQUIA = {"SIN PARROQUIA", "NINGUNA", "SIN DATOS"}
SPANISH_MONTHS = {
    "ENERO": 1,
    "FEBRERO": 2,
    "MARZO": 3,
    "ABRIL": 4,
    "MAYO": 5,
    "JUNIO": 6,
    "JULIO": 7,
    "AGOSTO": 8,
    "SEPTIEMBRE": 9,
    "SETIEMBRE": 9,
    "OCTUBRE": 10,
    "NOVIEMBRE": 11,
    "DICIEMBRE": 12,
}


class DryRunRollback(Exception):
    def __init__(self, stats):
        self.stats = stats


def clean(value, upper=True, max_length=None):
    if value is None:
        return None
    text = str(value).replace("\x00", " ")
    # Rellenos de Access ("TOMAS ILALUQUE --------", "--- - ---").
    text = re.sub(r"-{2,}", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" -|")
    if upper:
        text = text.upper()
    if text.strip().upper() in NULLISH:
        return None
    if max_length and len(text) > max_length:
        return text[:max_length]
    return text or None


def normalize_key(value):
    text = clean(value) or ""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^A-Z0-9]+", " ", text).strip()


def parse_date(value):
    text = clean(value)
    if not text:
        return None

    text = text.replace(".", "/").replace("-", "/")
    match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b", text)
    if match:
        day, month, year = [int(part) for part in match.groups()]
        if year < 100:
            year += 1900 if year > 30 else 2000
        try:
            return date(year, month, day)
        except ValueError:
            return None

    match = re.search(
        r"\b(\d{1,2})\s+DE\s+([A-ZÁÉÍÓÚÑ]+)\s+(?:DE\s+)?(\d{4})\b",
        text,
    )
    if match:
        day = int(match.group(1))
        month = SPANISH_MONTHS.get(normalize_key(match.group(2)))
        year = int(match.group(3))
        if month:
            try:
                return date(year, month, day)
            except ValueError:
                return None

    for fmt in ("%Y/%m/%d", "%Y-%m-%d"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            pass
    return None


def parse_civil_date(value):
    return parse_date(value)


def split_person_name(full_name):
    text = clean(full_name, max_length=220)
    if not text:
        return None

    text = re.sub(r"^(P\.?|PADRE|PBRO\.?|R\.?P\.?)\s+", "", text).strip()
    text = re.sub(r"\s+", " ", text)
    parts = text.split()

    if len(parts) == 1:
        return parts[0][:100], "SIN APELLIDO", None
    if len(parts) == 2:
        return parts[0][:100], parts[1][:100], None

    # Free-text legacy names usually contain given names plus one surname.
    return " ".join(parts[:-1])[:100], parts[-1][:100], None


def build_observaciones(*parts):
    valid = [part for part in (clean(p, max_length=500) for p in parts) if part]
    return "\n".join(valid) if valid else None


def fetch_dicts(query, params=None):
    with connection.cursor() as cursor:
        cursor.execute(query, params or [])
        columns = [col[0] for col in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def canonical_chapel_names():
    """Nombre normalizado de cada parroquia de Access -> nombre unificado a mostrar."""
    rows = fetch_dicts("select parregistro, parnombre from staging_access.stg_tabparroquias")
    by_ref = {clean(r["parregistro"]): clean(r["parnombre"], max_length=150) for r in rows}
    names = {}
    for ref, nombre in by_ref.items():
        if not nombre or ref in CAPILLAS_DESCARTADAS:
            continue
        target = CAPILLAS_UNIFICADAS.get(ref, ref)
        names[normalize_key(nombre)] = by_ref.get(target, target)
    return names


def get_migration_user():
    User = get_user_model()
    user = User.objects.filter(username="SuperAdmin").first()
    if not user:
        user = User.objects.filter(is_superuser=True).first()
    if not user:
        raise RuntimeError("No migration user found. Create SuperAdmin first.")
    return user


def get_or_create_person_by_legacy(legacy_source, legacy_ref, defaults):
    person = PersonaModel.objects.filter(
        legacy_source=legacy_source,
        legacy_ref=legacy_ref,
    ).first()
    if person:
        return person, False
    person = PersonaModel.objects.create(
        legacy_source=legacy_source,
        legacy_ref=legacy_ref,
        **defaults,
    )
    return person, True


def create_free_text_person(full_name, legacy_source, legacy_ref, tipo_persona):
    parsed = split_person_name(full_name)
    if not parsed:
        return None, False
    nombres, apellido_paterno, apellido_materno = parsed
    return get_or_create_person_by_legacy(
        legacy_source,
        legacy_ref,
        {
            "nombres": nombres,
            "apellido_paterno": apellido_paterno or "SIN APELLIDO",
            "apellido_materno": apellido_materno,
            "tipo_persona": tipo_persona,
        },
    )


def get_or_create_priest(name, priest_cache):
    key = normalize_key(name)
    if not key:
        return None, False
    if key in priest_cache:
        return priest_cache[key], False
    person, created = create_free_text_person(
        name,
        "access_sacerdote_nombre",
        key[:80],
        "SACERDOTE",
    )
    if person:
        person.estado_civil = "CONSAGRADO"
        person.sexo = person.sexo or "M"
        person.save(update_fields=["estado_civil", "sexo"])
        priest_cache[key] = person
    return person, created


def ensure_book(capilla, tipo_sacramento, numero_libro, fecha_apertura):
    numero = clean(numero_libro, max_length=50) or "SIN LIBRO"
    book, _ = LibroSacramentalModel.objects.get_or_create(
        capilla=capilla,
        tipo_sacramento=tipo_sacramento,
        numero_libro=numero,
        defaults={
            "fecha_apertura": fecha_apertura or date(1900, 1, 1),
            "estado": "ABIERTO",
        },
    )
    return book


def migrate_external_chapels(stats):
    parroquia, created = ParroquiaModel.objects.get_or_create(
        nombre="PARROQUIAS EXTERNAS",
        defaults={
            "diocesis": "ARQUIDIÓCESIS DE LA PAZ",
            "estado": "ACTIVA",
        },
    )
    stats["parroquias_externas_created"] += int(created)

    rows = fetch_dicts(
        """
        select parregistro, parnombre, parjurisdiccion, parlugar, parotro, parhabilitado
        from staging_access.stg_tabparroquias
        order by parregistro
        """
    )
    for row in rows:
        legacy_ref = clean(row["parregistro"], max_length=80)
        if not legacy_ref or legacy_ref in CAPILLAS_DESCARTADAS or legacy_ref in CAPILLAS_UNIFICADAS:
            stats["capillas_externas_unificadas"] += 1
            continue
        chapel = CapillaModel.objects.filter(
            legacy_source="access_tabparroquias",
            legacy_ref=legacy_ref,
        ).first()
        if chapel:
            stats["capillas_externas_skipped"] += 1
            continue
        nombre = clean(row["parnombre"], max_length=150) or f"PARROQUIA EXTERNA {legacy_ref}"
        chapel = CapillaModel.objects.create(
            parroquia=parroquia,
            nombre=nombre,
            ciudad=clean(row["parlugar"], max_length=100) or "SIN CIUDAD",
            municipio=clean(row["parjurisdiccion"], max_length=100) or "SIN JURISDICCION",
            direccion=clean(row["parotro"]),
            capacidad_personas=0,
            estado="ACTIVA" if clean(row["parhabilitado"]) == "S" else "INACTIVA",
            legacy_source="access_tabparroquias",
            legacy_ref=legacy_ref,
        )
        # Tipos de evento comunes: quedan registrados pero INACTIVOS (legacy_source) en parroquias externas
        ofrecer_tipos_comunes(chapel)
        stats["capillas_externas_created"] += 1


def migrate_base_people(stats):
    rows = fetch_dicts(
        """
        select percodigo, perregistro, pernombres, perapellido1, perapellido2,
               perlugarn, perfechanacimiento, persexo
        from staging_access.stg_tabpersona
        order by perregistro
        """
    )
    people_map = {}
    for row in rows:
        legacy_ref = clean(row["perregistro"], max_length=80)
        if not legacy_ref:
            stats["personas_skipped"] += 1
            continue

        sexo = clean(row["persexo"])
        fecha_nacimiento = parse_date(row["perfechanacimiento"])
        person, created = get_or_create_person_by_legacy(
            "access_tabpersona",
            legacy_ref,
            {
                "nombres": clean(row["pernombres"], max_length=100) or "SIN NOMBRE",
                "apellido_paterno": clean(row["perapellido1"], max_length=100) or "SIN APELLIDO",
                "apellido_materno": clean(row["perapellido2"], max_length=100),
                "fecha_nacimiento": fecha_nacimiento,
                "lugar_nacimiento": clean(row["perlugarn"], max_length=150),
                "sexo": "M" if sexo == "HOMBRE" else "F" if sexo == "MUJER" else None,
                "tipo_persona": "FIEL",
            },
        )
        people_map[legacy_ref] = person
        stats["personas_created" if created else "personas_skipped"] += 1
    return people_map


def migrate_priests(stats):
    priest_cache = {}
    rows = fetch_dicts(
        """
        select sacregistro, sacnombre
        from staging_access.stg_tabsacerdotes
        order by sacregistro
        """
    )
    for row in rows:
        legacy_ref = clean(row["sacregistro"], max_length=80)
        if not legacy_ref:
            continue
        parsed = split_person_name(row["sacnombre"])
        if not parsed:
            continue
        nombres, apellido_paterno, apellido_materno = parsed
        person, created = get_or_create_person_by_legacy(
            "access_tabsacerdotes",
            legacy_ref,
            {
                "nombres": nombres,
                "apellido_paterno": apellido_paterno,
                "apellido_materno": apellido_materno,
                "sexo": "M",
                "estado_civil": "CONSAGRADO",
                "tipo_persona": "SACERDOTE",
            },
        )
        priest_cache[normalize_key(row["sacnombre"])] = person
        stats["sacerdotes_created" if created else "sacerdotes_skipped"] += 1
    return priest_cache


def marginal_note_type(text):
    if text.startswith("RECTIFIC") or "MATRIMONIO" not in text:
        return "RECTIFICACION"
    return "MATRIMONIO"


def marginal_note_text(row, chapel_names):
    """Nota marginal de Access + cónyuge y parroquia del matrimonio (sección "nota matrimonio")."""
    # Access antepone "NINGUNO" a algunas notas reales ("NINGUNO RECTIFICACION DE ...").
    marginal = clean(re.sub(r"^\s*NINGUN[OA]\b[\s.,-]*", "", row["baunotasmarginales"] or "", flags=re.I))
    if not marginal:
        return None, None
    parroquia = clean(row["bauparroquiam"], max_length=150)
    parroquia = chapel_names.get(normalize_key(parroquia), parroquia)
    conyuge = clean(row["baupersonam"])
    return build_observaciones(
        marginal,
        f"CÓNYUGE: {conyuge}" if conyuge else None,
        f"PARROQUIA: {parroquia}" if parroquia else None,
    ), parroquia


def set_civil_registry(person, row):
    """Registro civil del bautizado: va a la persona, sin pisar lo que ya tenga."""
    values = {
        "reg_civil_oficialia": clean(row["bauregistrocivil"], max_length=50),
        "reg_civil_libro": clean(row["baulibrocivil"], max_length=50),
        "reg_civil_partida": clean(row["baupartidacivil"], max_length=50),
    }
    changed = [field for field, value in values.items() if value and not getattr(person, field)]
    for field in changed:
        setattr(person, field, values[field])
    if changed:
        person.save(update_fields=changed)
    return bool(changed)


def migrate_baptisms(stats, capilla, people_map, priest_cache, migration_user, chapel_names):
    source_people = {
        row["perregistro"]: row
        for row in fetch_dicts(
            """
            select perregistro, perpadre, permadre
            from staging_access.stg_tabpersona
            """
        )
    }
    rows = fetch_dicts(
        """
        select *
        from staging_access.stg_tabbautismo
        order by bauregistro
        """
    )
    for row in rows:
        legacy_ref = clean(row["bauregistro"], max_length=80)
        if not legacy_ref:
            stats["bautismos_skipped"] += 1
            continue
        if PartidaBaseModel.objects.filter(legacy_source="access_tabbautismo", legacy_ref=legacy_ref).exists():
            stats["bautismos_skipped"] += 1
            continue

        sacrament_date = parse_date(row["baufechabautismo"])
        bautizado = people_map.get(clean(row["perregistro"], max_length=80))
        if not sacrament_date or not bautizado:
            stats["bautismos_errors"] += 1
            continue

        person_row = source_people.get(clean(row["perregistro"], max_length=80), {})
        padre, _ = create_free_text_person(
            person_row.get("perpadre"),
            "access_bautismo_padre",
            f"{legacy_ref}:PADRE",
            "PADRE_MADRE",
        )
        madre, _ = create_free_text_person(
            person_row.get("permadre"),
            "access_bautismo_madre",
            f"{legacy_ref}:MADRE",
            "PADRE_MADRE",
        )
        padrino, _ = create_free_text_person(
            row["baunombrepadrino"],
            "access_bautismo_padrino",
            f"{legacy_ref}:PADRINO",
            "PADRINO_MADRINA",
        )
        madrina_name = row["baunombremadrina"] or row["baumadrina"]
        madrina, _ = create_free_text_person(
            madrina_name,
            "access_bautismo_madrina",
            f"{legacy_ref}:MADRINA",
            "PADRINO_MADRINA",
        )
        celebrante, _ = get_or_create_priest(row["baupadre1"], priest_cache)
        certificador, _ = get_or_create_priest(row["baupadre2"], priest_cache)

        book = ensure_book(capilla, "BAUTISMO", row["baulibro"], sacrament_date)
        partida = PartidaBaseModel.objects.create(
            libro=book,
            numero_folio=clean(row["baupagina"], max_length=50) or "SIN FOLIO",
            numero_partida=clean(row["baupartida"], max_length=50) or "SIN PARTIDA",
            fecha_sacramento=sacrament_date,
            sacerdote_celebrante=celebrante,
            sacerdote_certificador=certificador,
            nota_interna=build_observaciones(row["baunotasinternas"]),
            registrado_por=migration_user,
            legacy_source="access_tabbautismo",
            legacy_ref=legacy_ref,
        )
        bautismo = PartidaBautismoModel.objects.create(
            partida=partida,
            bautizado=bautizado,
            padre=padre,
            madre=madre,
            padrino=padrino,
            madrina=madrina,
            hijo_legitimo=True,
        )

        set_civil_registry(bautizado, row)
        descripcion, parroquia = marginal_note_text(row, chapel_names)
        if descripcion:
            NotaMarginalModel.objects.create(
                partida_bautismo=bautismo,
                tipo_anotacion=marginal_note_type(descripcion),
                partida_origen=None,
                descripcion=descripcion,
                fecha_decreto=sacrament_date,
                autorizado_por=certificador or celebrante or bautizado,
                parroquia_externa_nombre=parroquia,
            )
            stats["notas_marginales_created"] += 1

        stats["bautismos_created"] += 1


# Palabras que no distinguen una parroquia de otra al comparar nombres parecidos
PALABRAS_VACIAS_PARROQUIA = {
    "DE", "DEL", "LA", "LAS", "LOS", "EL", "Y", "SAN", "SANTA", "SANTO", "SANTIAGO", "APOSTOL", "NUESTRA", "SENORA",
    "NTRA", "SRA", "PARROQUIA", "CAPILLA", "SANTUARIO", "IGLESIA", "VIRGEN", "SENOR",
}


def _parecidas(a, b):
    return a == b or (min(len(a), len(b)) >= 5 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.85)


class ResolverCapillaBautismo:
    """
    Parroquia de bautismo de un contrayente en Access (bauParroquiaNovio/Novia: código de
    tabParroquias o nombre) -> CapillaModel. Aplica CAPILLAS_UNIFICADAS; si no existe ninguna
    capilla con ese nombre la crea solo con el nombre (registro_minimo, como "+ CAPILLA" del
    formulario) para completar sus datos después.
    """

    def __init__(self):
        self.externas = {c.legacy_ref: c for c in CapillaModel.objects.filter(legacy_source="access_tabparroquias")}
        filas = fetch_dicts("select parregistro, parnombre from staging_access.stg_tabparroquias")
        self.nombres_access = {clean(r["parregistro"]): clean(r["parnombre"], max_length=150) for r in filas}
        # Nombre -> parRegistro, para aplicar la lista revisada también cuando Access guarda el nombre.
        # Si un nombre se repite, gana el código que la lista ya unifica o descarta.
        self.codigos_por_nombre = {}
        for codigo, nombre in self.nombres_access.items():
            clave = normalize_key(nombre)
            if clave and (clave not in self.codigos_por_nombre
                          or codigo in CAPILLAS_UNIFICADAS or codigo in CAPILLAS_DESCARTADAS):
                self.codigos_por_nombre[clave] = codigo
        self.por_nombre = {}
        # Las capillas reales (sin legacy) ganan a las importadas con el mismo nombre
        for c in list(CapillaModel.objects.filter(legacy_source__isnull=True)) + list(
            CapillaModel.objects.filter(legacy_source__isnull=False)
        ):
            self.por_nombre.setdefault(normalize_key(c.nombre), c)
        self.creadas = 0
        self.enlaces_parecidos = {}  # nombre de Access -> capilla enlazada por parecido (para revisar)

    def parecida(self, clave):
        """
        Capilla ya registrada con un nombre casi igual: errores de tipeo ("ITALQUE" ~ "ITALAQUE") o
        el pueblo sin el santo patrono ("ITALAQUE" -> "SAN MIGUEL DE ITALAQUE"). Solo si hay una sola
        candidata; si hay varias o ninguna, devuelve None.
        """
        if clave in self.enlaces_parecidos:
            return self.enlaces_parecidos[clave]
        palabras = set(clave.split()) - PALABRAS_VACIAS_PARROQUIA
        candidatas = set()
        for otra, capilla in self.por_nombre.items():
            if difflib.SequenceMatcher(None, clave, otra).ratio() >= 0.9:
                candidatas.add(capilla.pk)
                continue
            otras = set(otra.split()) - PALABRAS_VACIAS_PARROQUIA
            if not palabras or not otras:
                continue
            # Cada palabra distintiva del nombre de Access está (casi igual) en la capilla, y alguna
            # es larga. No al revés: "UMALA COROCORO" no es "COROCORO" (diócesis, no parroquia).
            if max(len(w) for w in palabras) >= 5 and all(any(_parecidas(w, x) for x in otras) for w in palabras):
                candidatas.add(capilla.pk)
        elegida = None
        if len(candidatas) == 1:
            pk = candidatas.pop()
            elegida = next(c for c in self.por_nombre.values() if c.pk == pk)
        self.enlaces_parecidos[clave] = elegida
        return elegida

    def __call__(self, valor):
        ref = clean(valor, max_length=150)
        if ref and ref not in self.nombres_access:  # es un nombre, no un código
            if normalize_key(ref) in NOMBRES_SIN_PARROQUIA:
                return None
            ref = self.codigos_por_nombre.get(normalize_key(ref), ref)
        if not ref or ref in CAPILLAS_DESCARTADAS:
            return None
        destino = CAPILLAS_UNIFICADAS.get(ref, ref)
        if destino in self.externas:
            return self.externas[destino]
        nombre = self.nombres_access.get(destino, destino)
        if not nombre or re.fullmatch(r"\d+", nombre):
            return None  # código que no está en tabParroquias
        clave = normalize_key(nombre)
        capilla = self.por_nombre.get(clave) or self.parecida(clave)
        if capilla is None:
            capilla = CapillaModel.objects.create(
                nombre=nombre, registro_minimo=True, capacidad_personas=0,
                legacy_source="access_bautismo_contrayente", legacy_ref=clave[:80],
            )
            self.por_nombre[clave] = capilla
            self.creadas += 1
        return capilla


def source_people_parents():
    """perRegistro -> fila con perPadre y perMadre de tabPersona."""
    return {
        clean(row["perregistro"], max_length=80): row
        for row in fetch_dicts("select perregistro, perpadre, permadre from staging_access.stg_tabpersona")
    }


def marriage_family_data(row, legacy_ref, source_people, resolver):
    """Padres (de tabPersona) y parroquia de bautismo de cada contrayente, y lugar del matrimonio civil."""
    datos = {}
    for lado in ("novio", "novia"):
        persona = source_people.get(clean(row[f"perregistro{lado}"], max_length=80)) or {}
        datos[f"padre_{lado}"], _ = create_free_text_person(
            persona.get("perpadre"), f"access_matrimonio_padre_{lado}", f"{legacy_ref}:PADRE_{lado.upper()}", "PADRE_MADRE")
        datos[f"madre_{lado}"], _ = create_free_text_person(
            persona.get("permadre"), f"access_matrimonio_madre_{lado}", f"{legacy_ref}:MADRE_{lado.upper()}", "PADRE_MADRE")
        datos[f"capilla_bautismo_{lado}"] = resolver(row[f"bauparroquia{lado}"])
    # Texto libre de Access ("LA PAZ 12/05/1980"); el certificado lo muestra tal cual
    datos["reg_civil_lugar"] = clean(row["matlugarfechamatcivil"], max_length=150)
    return datos


def marriage_internal_note(row):
    civil = clean(row["matlugarfechamatcivil"])
    return build_observaciones(
        row["matnotasinternas"],
        f"LUGAR Y FECHA MATRIMONIO CIVIL: {civil}" if civil else None,
    )


def migrate_marriages(stats, capilla, people_map, priest_cache, migration_user):
    source_people = source_people_parents()
    resolver = ResolverCapillaBautismo()
    rows = fetch_dicts(
        """
        select *
        from staging_access.stg_tabmatrimonio
        order by matregistro
        """
    )
    for row in rows:
        legacy_ref = clean(row["matregistro"], max_length=80)
        if not legacy_ref:
            stats["matrimonios_skipped"] += 1
            continue
        if PartidaBaseModel.objects.filter(legacy_source="access_tabmatrimonio", legacy_ref=legacy_ref).exists():
            stats["matrimonios_skipped"] += 1
            continue

        sacrament_date = parse_date(row["matfechamatrimonio"])
        novio = people_map.get(clean(row["perregistronovio"], max_length=80))
        novia = people_map.get(clean(row["perregistronovia"], max_length=80))
        if not sacrament_date or not novio or not novia:
            stats["matrimonios_errors"] += 1
            continue

        testigo_1, _ = create_free_text_person(row["mattestigo1"], "access_matrimonio_testigo", f"{legacy_ref}:TESTIGO1", "TESTIGO")
        testigo_2, _ = create_free_text_person(row["mattestigo2"], "access_matrimonio_testigo", f"{legacy_ref}:TESTIGO2", "TESTIGO")
        padrino, _ = create_free_text_person(row["matpadrino1"], "access_matrimonio_padrino", f"{legacy_ref}:PADRINO", "PADRINO_MADRINA")
        madrina, _ = create_free_text_person(row["matpadrino2"], "access_matrimonio_madrina", f"{legacy_ref}:MADRINA", "PADRINO_MADRINA")
        celebrante, _ = get_or_create_priest(row["matpadre1"], priest_cache)
        certificador, _ = get_or_create_priest(row["matpadre2"], priest_cache)

        book = ensure_book(capilla, "MATRIMONIO", row["matlibrom"], sacrament_date)
        partida = PartidaBaseModel.objects.create(
            libro=book,
            numero_folio=clean(row["matpaginam"], max_length=50) or "SIN FOLIO",
            numero_partida=clean(row["matpartidam"], max_length=50) or "SIN PARTIDA",
            fecha_sacramento=sacrament_date,
            sacerdote_celebrante=celebrante,
            sacerdote_certificador=certificador,
            observaciones=build_observaciones(row["matnotasmarginales"]),
            nota_interna=marriage_internal_note(row),
            registrado_por=migration_user,
            legacy_source="access_tabmatrimonio",
            legacy_ref=legacy_ref,
        )
        PartidaMatrimonioModel.objects.create(
            partida=partida,
            novio=novio,
            novia=novia,
            testigo_1=testigo_1,
            testigo_2=testigo_2,
            padrino=padrino,
            madrina=madrina,
            reg_civil_oficialia=clean(row["matrc"], max_length=50),
            reg_civil_libro=clean(row["matlibro"], max_length=50),
            reg_civil_partida=clean(row["matpartida"], max_length=50),
            reg_civil_fecha=parse_civil_date(row["matlugarfechamatcivil"]),
            **marriage_family_data(row, legacy_ref, source_people, resolver),
        )
        stats["matrimonios_created"] += 1
    stats["capillas_bautismo_contrayentes_creadas"] += resolver.creadas


def empty_stats():
    keys = [
        "parroquias_externas_created",
        "capillas_externas_created",
        "capillas_externas_skipped",
        "capillas_externas_unificadas",
        "personas_created",
        "personas_skipped",
        "sacerdotes_created",
        "sacerdotes_skipped",
        "bautismos_created",
        "bautismos_skipped",
        "bautismos_errors",
        "matrimonios_created",
        "matrimonios_skipped",
        "matrimonios_errors",
        "notas_marginales_created",
        "capillas_bautismo_contrayentes_creadas",
    ]
    return {key: 0 for key in keys}


def get_target_chapel(nombre):
    """Capilla real (del seed) que recibe los libros de Access; nunca la sede por defecto."""
    return CapillaModel.objects.get(nombre=nombre, legacy_source__isnull=True)


def run(execute, capilla_nombre=DEFAULT_CAPILLA):
    stats = empty_stats()
    capilla = get_target_chapel(capilla_nombre)
    migration_user = get_migration_user()

    with transaction.atomic():
        migrate_external_chapels(stats)
        people_map = migrate_base_people(stats)
        priest_cache = migrate_priests(stats)
        migrate_baptisms(stats, capilla, people_map, priest_cache, migration_user, canonical_chapel_names())
        migrate_marriages(stats, capilla, people_map, priest_cache, migration_user)

        if not execute:
            raise DryRunRollback(stats)

    return stats


def dry_run_report(capilla_nombre=DEFAULT_CAPILLA):
    stats = empty_stats()
    capilla = get_target_chapel(capilla_nombre)
    get_migration_user()

    stats["capilla_destino"] = str(capilla)

    stats["personas_base_total"] = len(fetch_dicts("select perregistro from staging_access.stg_tabpersona"))
    stats["personas_base_ya_migradas"] = PersonaModel.objects.filter(legacy_source="access_tabpersona").count()
    stats["sacerdotes_catalogo_total"] = len(fetch_dicts("select sacregistro from staging_access.stg_tabsacerdotes"))
    stats["parroquias_externas_total"] = len(fetch_dicts("select parregistro from staging_access.stg_tabparroquias"))

    baptism_rows = fetch_dicts(
        """
        select bauregistro, baufechabautismo, baulibro, baupagina, baupartida, perregistro
        from staging_access.stg_tabbautismo
        """
    )
    marriage_rows = fetch_dicts(
        """
        select matregistro, matfechamatrimonio, matlibrom, matpaginam, matpartidam,
               perregistronovio, perregistronovia, matlugarfechamatcivil
        from staging_access.stg_tabmatrimonio
        """
    )
    person_refs = {
        row["perregistro"]
        for row in fetch_dicts("select perregistro from staging_access.stg_tabpersona")
    }

    stats["bautismos_total"] = len(baptism_rows)
    stats["bautismos_fecha_invalida"] = sum(1 for row in baptism_rows if not parse_date(row["baufechabautismo"]))
    stats["bautismos_sin_persona"] = sum(1 for row in baptism_rows if row["perregistro"] not in person_refs)
    stats["bautismos_ya_migrados"] = PartidaBaseModel.objects.filter(legacy_source="access_tabbautismo").count()

    stats["matrimonios_total"] = len(marriage_rows)
    stats["matrimonios_fecha_invalida"] = sum(1 for row in marriage_rows if not parse_date(row["matfechamatrimonio"]))
    stats["matrimonios_sin_novio"] = sum(1 for row in marriage_rows if row["perregistronovio"] not in person_refs)
    stats["matrimonios_sin_novia"] = sum(1 for row in marriage_rows if row["perregistronovia"] not in person_refs)
    stats["matrimonios_civil_fecha_extraible"] = sum(1 for row in marriage_rows if parse_civil_date(row["matlugarfechamatcivil"]))
    stats["matrimonios_ya_migrados"] = PartidaBaseModel.objects.filter(legacy_source="access_tabmatrimonio").count()

    stats["dry_run"] = "validation only; no rows inserted"
    return stats


def main():
    parser = argparse.ArgumentParser(description="Migrate Access staging data into FidesSystem final tables.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Run all transformations and roll back.")
    mode.add_argument("--execute", action="store_true", help="Persist the migration.")
    parser.add_argument("--capilla", default=DEFAULT_CAPILLA, help="Nombre exacto de la capilla destino de los libros.")
    args = parser.parse_args()

    if args.dry_run:
        stats = dry_run_report(args.capilla)
    else:
        stats = run(execute=True, capilla_nombre=args.capilla)

    print("Migration summary")
    for key, value in stats.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
