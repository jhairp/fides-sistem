import { useCallback, useEffect, useState } from 'react';
import type { Intercambio } from '../domain/types';
import { eventosService } from '../services/eventos';

const CAMBIO = 'intercambios-cambio';
const CADA_MS = 60_000;

/** Pedidos de intercambio del sacerdote. La campana y la pantalla se mantienen iguales: al cambiar una, avisa a la otra. */
export const useIntercambios = (activo: boolean) => {
  const [avisos, setAvisos] = useState<{ recibidos: Intercambio[]; respuestas: Intercambio[] }>({ recibidos: [], respuestas: [] });
  useEffect(() => {
    if (!activo) return;
    // Si falla, quedan los avisos anteriores y se reintenta en la próxima vuelta
    const cargar = () => { eventosService.intercambios().then(setAvisos).catch(() => undefined); };
    cargar();
    const reloj = setInterval(cargar, CADA_MS);
    window.addEventListener(CAMBIO, cargar);
    window.addEventListener('focus', cargar);
    return () => {
      clearInterval(reloj);
      window.removeEventListener(CAMBIO, cargar);
      window.removeEventListener('focus', cargar);
    };
  }, [activo]);
  const actualizar = useCallback(() => { window.dispatchEvent(new Event(CAMBIO)); }, []);
  const marcarVistas = useCallback(() => eventosService.intercambiosVistos().then(actualizar).catch(() => undefined), [actualizar]);
  return { ...(activo ? avisos : { recibidos: [], respuestas: [] }), actualizar, marcarVistas };
};
