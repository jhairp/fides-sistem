import { useEffect, useState } from 'react';
import type { CapillaPublica } from '../../domain/types';
import { publicoService } from '../../services/publico';

/** Capillas publicadas. `capillas` es null mientras cargan. */
export const useCapillasPublicas = () => {
  const [capillas, setCapillas] = useState<CapillaPublica[] | null>(null);
  const [fallo, setFallo] = useState(false);
  useEffect(() => {
    publicoService.capillas().then(setCapillas).catch(() => { setFallo(true); setCapillas([]); });
  }, []);
  return { capillas, fallo };
};
