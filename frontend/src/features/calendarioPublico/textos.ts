import type { CapillaPublica } from '../../domain/types';
import { nombrePropio, oracion } from '../../utils/texto';
import { DIAS_LARGOS } from '../eventos/calendario';

/** Dirección para leer; lo que lleva números (códigos de Google, «N° 12B») queda en mayúsculas y tras cada coma va mayúscula. */
export const direccionLegible = (d: string) => nombrePropio(d).replace(/\S*\d\S*|(?<=, )\p{L}/gu, (t) => t.toUpperCase());

export const urlMapa = (c: CapillaPublica) =>
  `https://www.google.com/maps?q=${encodeURIComponent(c.coordenadas_gps || c.direccion)}`;

/** Junta los días con las mismas horas: «Lunes a viernes», «Lunes, miércoles y viernes». */
export const horariosPorDias = (horas: string[][]) => {
  const grupos = new Map<string, number[]>();
  horas.forEach((h, dia) => { if (h.length) grupos.set(h.join(), [...(grupos.get(h.join()) || []), dia]); });
  return [...grupos].map(([clave, dias]) => {
    const nombres = dias.map((d) => DIAS_LARGOS[d]);
    const ultimo = nombres[nombres.length - 1];
    const seguidos = dias.length > 2 && dias[dias.length - 1] - dias[0] === dias.length - 1;
    const texto = nombres.length === 1 ? ultimo : seguidos ? `${nombres[0]} A ${ultimo}` : `${nombres.slice(0, -1).join(', ')} Y ${ultimo}`;
    return { dias: oracion(texto), horas: clave.split(',') };
  });
};
