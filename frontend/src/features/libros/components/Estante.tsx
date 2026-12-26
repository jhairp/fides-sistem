import React from 'react';
import { Check } from 'lucide-react';
import type { LibroSacramental } from '../../../domain/types';
import { contar, estaCompleto, porcentaje, sacramentoDe, vacios } from '../utils';

// Alturas apenas distintas, siempre la misma para cada libro: así la fila se lee como libros y no como barras
const ALTURAS = ['h-38', 'h-40', 'h-36', 'h-39', 'h-37'];

const Lomo: React.FC<{ libro: LibroSacramental; onAbrir: () => void }> = ({ libro, onAbrir }) => {
  const { nombre, color } = sacramentoDe(libro.tipo_sacramento);
  const completo = estaCompleto(libro);
  const lleno = porcentaje(libro);
  const detalle = `Libro ${libro.numero_libro} de ${nombre}: ${completo ? 'completo' : `faltan ${contar(vacios(libro), 'partida')}`}${libro.estado === 'ARCHIVADO' ? ' (archivado)' : ''}`;
  // Un número corto va de frente; los nombres («EMERGENCIA», «REP-II») van a lo largo del lomo
  const largo = libro.numero_libro.length > 4;
  const alto = ALTURAS[[...libro.numero_libro].reduce((n, c) => n + c.charCodeAt(0), 0) % ALTURAS.length];
  return (
    <button type="button" onClick={onAbrir} title={detalle} aria-label={detalle}
      className="group flex flex-col items-center justify-end cursor-pointer focus-visible:relative focus-visible:z-10">
      <span className={`relative block w-11 ${alto} mx-0.5 rounded-t overflow-hidden motion-safe:transition-transform group-hover:-translate-y-2 ${color} ${libro.estado === 'ARCHIVADO' ? 'opacity-60' : ''}`}>
        {/* El color sube por el lomo hasta donde llega lo registrado */}
        <svg className="absolute inset-0 w-full h-full fill-current" aria-hidden="true">
          <rect width="100%" height="100%" opacity="0.28" />
          <rect width="100%" y={`${100 - lleno}%`} height={`${lleno}%`} />
          <rect width="100%" height="6" />
          {/* Nervios y brillo del lomo */}
          <g className="fill-white" opacity="0.35">
            <rect width="100%" y="9" height="1.5" />
            <rect width="100%" y="80%" height="1.5" />
            <rect width="100%" y="84%" height="1.5" />
          </g>
          <rect className="fill-white" opacity="0.14" x="3" width="5" height="100%" />
          <rect className="fill-black" opacity="0.14" x="90%" width="10%" height="100%" />
        </svg>
        <span className={`absolute inset-x-1 top-4 rounded-sm bg-white text-[#3E2716] font-titulo font-extrabold leading-none lining-nums grid place-items-center ${largo ? 'h-28 text-sm [writing-mode:vertical-rl]' : 'h-7 text-lg'}`}>
          {libro.numero_libro}
        </span>
      </span>
      <span className="w-full h-6 grid place-items-center bg-azul-suave dark:bg-slate-700 text-xs font-semibold tabular-nums text-texto dark:text-slate-100">
        {completo ? <Check className="w-4 h-4" strokeWidth={3} /> : `${lleno}%`}
      </span>
    </button>
  );
};

/** Libros de un sacramento, de pie sobre la tabla. La tabla sigue hasta el borde aunque la fila no se llene. */
export const Estante: React.FC<{ titulo: string; libros: LibroSacramental[]; onAbrir: (l: LibroSacramental) => void }> = ({ titulo, libros, onAbrir }) => {
  const incompletos = libros.filter((l) => !estaCompleto(l)).length;
  return (
    <section>
      <h3 className="flex flex-wrap items-baseline gap-x-3 text-lg font-semibold text-texto dark:text-slate-100">
        {titulo}
        <span className="text-sm font-normal text-gris dark:text-slate-400">
          {contar(libros.length, 'libro')}, {incompletos ? contar(incompletos, 'incompleto') : 'todos completos'}
        </span>
      </h3>
      <div className="mt-3 flex flex-wrap items-end gap-y-5 after:content-[''] after:flex-1 after:h-6 after:bg-azul-suave dark:after:bg-slate-700">
        {libros.map((l) => <Lomo key={l.id} libro={l} onAbrir={() => onAbrir(l)} />)}
      </div>
    </section>
  );
};
