import { useEffect, useState } from 'react';
import type { OpcionSacerdote } from '../../domain/types';
import type { OpcionSelect } from '../../components/common/SelectBuscador';
import { sacerdotesService } from '../../services/sacerdotes';

/** Sacerdotes de la parroquia de la capilla (vacío mientras no haya capilla) y cómo sumar uno recién agregado. */
export const useSacerdotes = (capilla?: string | null) => {
  const [cargado, setCargado] = useState<{ capilla: string; lista: OpcionSacerdote[] } | null>(null);
  useEffect(() => {
    if (!capilla) return;
    let vigente = true;
    sacerdotesService.opciones(capilla)
      .catch(() => [])
      .then((lista) => { if (vigente) setCargado({ capilla, lista }); });
    return () => { vigente = false; };
  }, [capilla]);
  const agregar = (s: OpcionSacerdote) => setCargado((c) => c && { ...c, lista: [...c.lista, s] });
  return { sacerdotes: cargado && cargado.capilla === capilla ? cargado.lista : [], agregar };
};

/** Opciones del selector; el sacerdote ya elegido se muestra siempre, aunque ya no esté en la parroquia. */
export const opcionesSacerdote = (
  sacerdotes: OpcionSacerdote[], elegido: string, nombreElegido?: string | null, admiteInvitado = true,
): OpcionSelect[] => {
  const opciones = sacerdotes
    .filter((s) => admiteInvitado || s.vinculo === 'PROPIO')
    .map((s) => ({ value: s.id, label: s.vinculo === 'INVITADO' ? `${s.nombre_completo} (INVITADO)` : s.nombre_completo }));
  if (elegido && !opciones.some((o) => o.value === elegido)) {
    opciones.unshift({ value: elegido, label: nombreElegido || 'SACERDOTE DE OTRA PARROQUIA' });
  }
  return opciones;
};
