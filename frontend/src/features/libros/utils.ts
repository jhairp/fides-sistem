import type { LibroSacramental } from '../../domain/types';

export type TipoSacramento = LibroSacramental['tipo_sacramento'];

export const PAGINAS_BASE = 400;
export const PARTIDAS_POR_PAGINA_BASE = 3;

/** Orden de los estantes, nombres y color del lomo de cada sacramento (tokens en `index.css`). */
export const SACRAMENTOS: { clave: TipoSacramento; nombre: string; plural: string; color: string; fondo: string }[] = [
  { clave: 'BAUTISMO', nombre: 'bautismo', plural: 'Bautismos', color: 'text-libro-bautismo', fondo: 'bg-libro-bautismo' },
  { clave: 'COMUNION', nombre: 'primera comunión', plural: 'Primeras comuniones', color: 'text-libro-comunion', fondo: 'bg-libro-comunion' },
  { clave: 'CONFIRMACION', nombre: 'confirmación', plural: 'Confirmaciones', color: 'text-libro-confirmacion', fondo: 'bg-libro-confirmacion' },
  { clave: 'MATRIMONIO', nombre: 'matrimonio', plural: 'Matrimonios', color: 'text-libro-matrimonio', fondo: 'bg-libro-matrimonio' },
];

export const sacramentoDe = (tipo: TipoSacramento) => SACRAMENTOS.find((s) => s.clave === tipo) ?? SACRAMENTOS[0];

export const capacidad = (l: Pick<LibroSacramental, 'paginas' | 'partidas_por_pagina'>) => l.paginas * l.partidas_por_pagina;

export const vacios = (l: LibroSacramental) => l.lugares_vacios ?? capacidad(l);

export const estaCompleto = (l: LibroSacramental) => vacios(l) === 0;

/** Hacia abajo: un libro al que le falta una sola partida no llega a 100. */
export const porcentaje = (l: LibroSacramental) => Math.floor(((capacidad(l) - vacios(l)) / capacidad(l)) * 100);

export const numero = (n: number) => n.toLocaleString('es-BO');

export const contar = (n: number, singular: string, plural = `${singular}s`) => `${numero(n)} ${n === 1 ? singular : plural}`;

/** [1, 2, 3, 7] pasa a «1 a 3, 7». */
export const rangos = (paginas: number[]): string => {
  const partes: [number, number][] = [];
  paginas.forEach((p) => {
    const ultimo = partes[partes.length - 1];
    if (ultimo && ultimo[1] === p - 1) ultimo[1] = p;
    else partes.push([p, p]);
  });
  return partes.map(([a, b]) => (a === b ? `${a}` : `${a} a ${b}`)).join(', ');
};
