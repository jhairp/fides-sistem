import { mismoDia, sumarDias } from '../eventos/calendario';

const largo = new Intl.DateTimeFormat('es-BO', { weekday: 'long', day: 'numeric', month: 'long' });

/** «Hoy», «Mañana» o el día de la semana con su fecha. */
export const diaEnPalabras = (iso: string): string => {
  const d = new Date(iso);
  const hoy = new Date();
  const texto = largo.format(d);
  if (mismoDia(d, hoy)) return `Hoy, ${texto}`;
  if (mismoDia(d, sumarDias(hoy, 1))) return `Mañana, ${texto}`;
  return texto.charAt(0).toUpperCase() + texto.slice(1);
};

export const duracion = (min: number): string => {
  const h = Math.floor(min / 60);
  const m = min % 60;
  return [h && `${h} ${h === 1 ? 'hora' : 'horas'}`, m && `${m} minutos`].filter(Boolean).join(' y ');
};
