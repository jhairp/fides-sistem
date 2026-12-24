import { useCallback, useEffect, useState } from 'react';
import type { AvisosSacerdote } from '../domain/types';
import { eventosService } from '../services/eventos';

const VACIO: AvisosSacerdote = { recibidos: [], respuestas: [], nuevos: [] };
const CAMBIO = 'intercambios-cambio';
const CADA_MS = 60_000;

/** Avisos del sacerdote: eventos nuevos e intercambios. La campana y la pantalla se mantienen iguales: al cambiar una, avisa a la otra. */
export const useIntercambios = (activo: boolean) => {
  const [avisos, setAvisos] = useState(VACIO);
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
  const marcarEventos = useCallback((ids: string[]) => eventosService.eventosVistos(ids).then(actualizar).catch(() => undefined), [actualizar]);
  return { ...(activo ? avisos : VACIO), actualizar, marcarVistas, marcarEventos };
};
