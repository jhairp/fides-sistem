"""Corrige en sitio los datos ya importados desde Access, sin cambiar IDs.

Aplica sobre la base existente las mismas reglas que hoy usa migrate_access_to_fides.py:
- quita los rellenos "-----" de las personas importadas;
- deja de mostrar "LEGACY ..." en las notas marginales (la referencia sigue en legacy_ref);
- mueve el registro civil del bautismo a la persona bautizada;
- pasa la nota interna de Access al campo nota_interna;
- rehace las notas marginales de matrimonio y borra las "NINGUNO -----" vacías;
- unifica las parroquias externas duplicadas (CAPILLAS_UNIFICADAS).

Requisitos: correr antes `manage.py migrate` y `manage.py seed_data` (crea las capillas reales),
y tener un pg_dump reciente. Uso: --dry-run (revierte todo) o --execute.
"""
import argparse
import re

from migrate_access_to_fides import (  # noqa: E402  (configura Django al importarse)
    CAPILLAS_DESCARTADAS,
    CAPILLAS_UNIFICADAS,
    DryRunRollback,
    build_observaciones,
    canonical_chapel_names,
    clean,
    fetch_dicts,
    marginal_note_text,
    marginal_note_type,
    marriage_internal_note,
    set_civil_registry,
    split_person_name,
)

from collections import Counter  # noqa: E402

from django.db import transaction  # noqa: E402

from apps.liturgia.models import EventoLiturgicoModel  # noqa: E402
from apps.sacramentos.models import (  # noqa: E402
    CapillaModel,
    NotaMarginalModel,
    PartidaBautismoModel,
    PartidaMatrimonioModel,
    PersonaModel,
)

CAMPOS_NOMBRE = ["nombres", "apellido_paterno", "apellido_materno", "lugar_nacimiento"]
# Personas con nombre completo en un solo campo de Access (se partieron al importar).
FUENTES_SEPARADAS = ("access_tabpersona",)


def old_clean(value):
    """La limpieza que hacía el script antes de este cambio (para reconocer lo importado)."""
    return re.sub(r"\s+", " ", str(value or "").replace("\x00", " ").strip()).upper()


def reparar_personas(stats):
    qs = PersonaModel.objects.filter(legacy_source__startswith="access_")
    sucias = [
        p for p in qs.only("id", "legacy_source", *CAMPOS_NOMBRE).iterator(chunk_size=5000)
        if any("--" in (getattr(p, c) or "") for c in CAMPOS_NOMBRE)
    ]
    for p in sucias:
        p.lugar_nacimiento = clean(p.lugar_nacimiento, max_length=150)
        if p.legacy_source in FUENTES_SEPARADAS:
            p.nombres = clean(p.nombres, max_length=100) or "SIN NOMBRE"
            p.apellido_paterno = clean(p.apellido_paterno, max_length=100) or "SIN APELLIDO"
            p.apellido_materno = clean(p.apellido_materno, max_length=100)
        else:
            paterno = None if p.apellido_paterno == "SIN APELLIDO" else p.apellido_paterno
            completo = " ".join(x for x in (p.nombres, paterno, p.apellido_materno) if x)
            nombres, paterno, materno = split_person_name(completo) or ("SIN NOMBRE", "SIN APELLIDO", None)
            p.nombres, p.apellido_paterno, p.apellido_materno = nombres, paterno or "SIN APELLIDO", materno
    PersonaModel.objects.bulk_update(sucias, CAMPOS_NOMBRE, batch_size=2000)
    stats["personas_limpiadas"] = len(sucias)


def reparar_bautismos(stats, chapel_names):
    rows = {
        clean(r["bauregistro"], max_length=80): r
        for r in fetch_dicts(
            """
            select bauregistro, baunotasinternas, baunotasmarginales, baupersonam, bauparroquiam,
                   bauregistrocivil, baulibrocivil, baupartidacivil
            from staging_access.stg_tabbautismo
            """
        )
    }
    notas = {}
    for nota in NotaMarginalModel.objects.filter(partida_bautismo__partida__legacy_source="access_tabbautismo"):
        notas.setdefault(nota.partida_bautismo_id, []).append(nota)

    bautismos = PartidaBautismoModel.objects.filter(
        partida__legacy_source="access_tabbautismo"
    ).select_related("partida", "bautizado")
    borrar, actualizar = [], []
    for b in bautismos.iterator(chunk_size=2000):
        row = rows.get(b.partida.legacy_ref)
        if not row:
            stats["bautismos_sin_staging"] += 1
            continue
        p = b.partida
        # Solo se toca lo que sigue tal como lo dejó la importación.
        if (p.observaciones or "").startswith("LEGACY BAUTISMO"):
            p.observaciones = None
            p.nota_interna = p.nota_interna or build_observaciones(row["baunotasinternas"])
            p.save(update_fields=["observaciones", "nota_interna"])
            stats["bautismos_observaciones_limpiadas"] += 1
        stats["bautizados_reg_civil"] += int(set_civil_registry(b.bautizado, row))

        importada = old_clean(row["baunotasmarginales"])[:400]
        descripcion, parroquia = marginal_note_text(row, chapel_names)
        for nota in notas.get(b.pk, []):
            if not importada or not nota.descripcion.startswith(importada):
                continue  # nota creada en el sistema: no se toca
            if not descripcion:
                borrar.append(nota.pk)
                continue
            nota.descripcion = descripcion
            nota.tipo_anotacion = marginal_note_type(descripcion)
            nota.parroquia_externa_nombre = parroquia
            actualizar.append(nota)

    NotaMarginalModel.objects.bulk_update(
        actualizar, ["descripcion", "tipo_anotacion", "parroquia_externa_nombre"], batch_size=2000
    )
    # ponytail: borrado físico autorizado por Jhair (2026-12-16) solo para las notas vacías importadas.
    NotaMarginalModel.objects.filter(pk__in=borrar).delete()
    stats["notas_marginales_actualizadas"] = len(actualizar)
    stats["notas_marginales_vacias_borradas"] = len(borrar)


def reparar_matrimonios(stats):
    rows = {
        clean(r["matregistro"], max_length=80): r
        for r in fetch_dicts(
            """
            select matregistro, matnotasinternas, matnotasmarginales, matlugarfechamatcivil
            from staging_access.stg_tabmatrimonio
            """
        )
    }
    for m in PartidaMatrimonioModel.objects.filter(
        partida__legacy_source="access_tabmatrimonio", partida__observaciones__startswith="LEGACY MATRIMONIO"
    ).select_related("partida"):
        row = rows.get(m.partida.legacy_ref)
        if not row:
            continue
        m.partida.observaciones = build_observaciones(row["matnotasmarginales"])
        m.partida.nota_interna = m.partida.nota_interna or marriage_internal_note(row)
        m.partida.save(update_fields=["observaciones", "nota_interna"])
        stats["matrimonios_observaciones_limpiadas"] += 1


def unificar_capillas(stats):
    externas = {c.legacy_ref: c for c in CapillaModel.objects.filter(legacy_source="access_tabparroquias")}
    for ref in list(CAPILLAS_UNIFICADAS) + sorted(CAPILLAS_DESCARTADAS):
        duplicada = externas.get(ref)
        if not duplicada:
            continue
        destino_ref = CAPILLAS_UNIFICADAS.get(ref)
        if destino_ref is None:
            destino = None
        elif destino_ref in externas:
            destino = externas[destino_ref]
        else:
            destino = CapillaModel.objects.get(nombre=destino_ref, legacy_source__isnull=True)

        referencias = duplicada.libros.count() + duplicada.usuarios_asignados.count()
        eventos = EventoLiturgicoModel.objects.filter(capilla=duplicada)
        if destino is None and (referencias or eventos.exists()):
            stats["capillas_no_borradas_por_referencias"] += 1
            continue
        if destino is not None:
            duplicada.libros.update(capilla=destino)
            destino.usuarios_asignados.add(*duplicada.usuarios_asignados.all())
            stats["eventos_reasignados"] += eventos.update(capilla=destino)
        duplicada.usuarios_asignados.clear()
        # ponytail: borrado físico autorizado por Jhair (2026-12-16) solo para capillas duplicadas de Access.
        duplicada.delete()
        stats["capillas_unificadas"] += 1


def run(execute):
    stats = Counter()
    with transaction.atomic():
        unificar_capillas(stats)
        reparar_personas(stats)
        reparar_bautismos(stats, canonical_chapel_names())
        reparar_matrimonios(stats)
        if not execute:
            raise DryRunRollback(stats)
    return stats


def main():
    parser = argparse.ArgumentParser(description="Corregir en sitio los datos importados desde Access.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Calcular todo y revertir.")
    mode.add_argument("--execute", action="store_true", help="Guardar los cambios.")
    args = parser.parse_args()
    try:
        stats = run(execute=args.execute)
    except DryRunRollback as rollback:
        stats = rollback.stats
        stats["dry_run"] = "revertido; no se guardó nada"
    print("Resumen de la reparación")
    for key, value in stats.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
