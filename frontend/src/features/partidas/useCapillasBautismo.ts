import { useEffect, useState } from 'react';
import type { CapillaOpcion } from '../../domain/types';
import { partidasService } from '../../services/partidas';

/** Capillas para el lugar de bautismo (se cargan una vez por formulario). */
export const useCapillasBautismo = () => {
  const [capillas, setCapillas] = useState<CapillaOpcion[]>([]);
  useEffect(() => {
    partidasService.getCapillasBautismo().then(setCapillas).catch(() => setCapillas([]));
  }, []);
  const agregar = (c: CapillaOpcion) =>
    setCapillas((cs) => (cs.some((x) => x.id === c.id) ? cs : [...cs, c].sort((a, b) => a.nombre.localeCompare(b.nombre))));
  return { capillas, agregar };
};
