"""Completa los matrimonios ya importados desde Access con los datos del certificado oficial.

Por cada partida de matrimonio importada (legacy_source="access_tabmatrimonio") llena, solo
donde hoy están vacíos:
- padre y madre del esposo y de la esposa (tabPersona.perPadre / perMadre de cada contrayente);
- parroquia de bautismo de cada uno (tabMatrimonio.bauParroquiaNovio / bauParroquiaNovia),
  unificada con CAPILLAS_UNIFICADAS; si no existe una capilla con ese nombre se crea solo con
  el nombre (registro_minimo) para completar sus datos después;
- lugar y fecha del matrimonio civil (tabMatrimonio.matLugarFechaMatCivil, texto libre).

No toca lo que ya se haya cargado o corregido a mano en el sistema y no cambia IDs.

Requisitos: `manage.py migrate` (migraciones 0007 en adelante), la tabla staging_access cargada
y un pg_dump reciente. Uso: --dry-run (calcula y revierte) o --execute.
"""
import argparse
from collections import Counter

from migrate_access_to_fides import (  # noqa: E402  (configura Django al importarse)
    DryRunRollback,
    ResolverCapillaBautismo,
    clean,
    fetch_dicts,
    marriage_family_data,
    source_people_parents,
)

from django.db import transaction  # noqa: E402

from apps.sacramentos.models import PartidaMatrimonioModel  # noqa: E402

CAMPOS = ["padre_novio", "madre_novio", "padre_novia", "madre_novia",
          "capilla_bautismo_novio", "capilla_bautismo_novia", "reg_civil_lugar"]


def completar(stats):
    filas = {
        clean(r["matregistro"], max_length=80): r
        for r in fetch_dicts(
            """
            select matregistro, perregistronovio, perregistronovia, bauparroquianovio, bauparroquianovia,
                   matlugarfechamatcivil
            from staging_access.stg_tabmatrimonio
            """
        )
    }
    padres = source_people_parents()
    resolver = ResolverCapillaBautismo()
    cambiados = []
    qs = PartidaMatrimonioModel.objects.filter(partida__legacy_source="access_tabmatrimonio").select_related("partida")
    for m in qs.iterator(chunk_size=2000):
        fila = filas.get(m.partida.legacy_ref)
        if not fila:
            stats["sin_fila_en_staging"] += 1
            continue
        datos = marriage_family_data(fila, m.partida.legacy_ref, padres, resolver)
        cambio = False
        for campo in CAMPOS:
            if getattr(m, campo) in (None, "") and datos.get(campo):
                setattr(m, campo, datos[campo])
                stats[f"{campo}_llenado"] += 1
                cambio = True
        if cambio:
            cambiados.append(m)
    PartidaMatrimonioModel.objects.bulk_update(cambiados, CAMPOS, batch_size=1000)
    stats["matrimonios_revisados"] = qs.count()
    stats["matrimonios_completados"] = len(cambiados)
    stats["capillas_bautismo_creadas"] = resolver.creadas
    enlaces = {k: v for k, v in resolver.enlaces_parecidos.items() if v is not None}
    stats["parroquias_enlazadas_por_parecido"] = len(enlaces)
    for nombre, capilla in sorted(enlaces.items()):
        print(f"  enlazada por parecido: {nombre} -> {capilla.nombre}")


def run(execute):
    stats = Counter()
    with transaction.atomic():
        completar(stats)
        if not execute:
            raise DryRunRollback(stats)
    return stats


def main():
    parser = argparse.ArgumentParser(description="Completar los matrimonios importados de Access (padres, bautismo, civil).")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Calcular todo y revertir.")
    mode.add_argument("--execute", action="store_true", help="Guardar los cambios.")
    args = parser.parse_args()
    try:
        stats = run(execute=args.execute)
    except DryRunRollback as rollback:
        stats = rollback.stats
        stats["dry_run"] = "revertido; no se guardó nada"
    print("Resumen")
    for key, value in stats.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
