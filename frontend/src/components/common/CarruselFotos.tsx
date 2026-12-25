import React, { useRef, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { urlFoto } from '../../services/api';

interface Props {
  fotos: string[]; // ids
  nombre: string; // de quién son, para el texto alternativo
  /** Alto o proporción del marco (ej. `aspect-[4/3]`) */
  className?: string;
  /** Al tocar una foto */
  onFoto?: (i: number) => void;
}

const flechaCls = 'absolute top-1/2 -translate-y-1/2 w-9 h-9 grid place-items-center rounded-full bg-white/90 hover:bg-white text-blue-900 shadow cursor-pointer';

/** Fotos en fila que se pasan con el dedo, con las flechas o con el teclado. */
export const CarruselFotos: React.FC<Props> = ({ fotos, nombre, className = '', onFoto }) => {
  const pista = useRef<HTMLDivElement>(null);
  const [actual, setActual] = useState(0);
  const mover = (n: number) => {
    const el = pista.current;
    el?.scrollTo({ left: ((actual + n + fotos.length) % fotos.length) * el.clientWidth });
  };

  return (
    <div role="group" aria-label={`Fotos de ${nombre}`} className={`relative overflow-hidden bg-ingreso dark:bg-slate-800 ${className}`}>
      <div
        ref={pista}
        onScroll={(e) => setActual(Math.round(e.currentTarget.scrollLeft / e.currentTarget.clientWidth))}
        className="absolute inset-0 flex overflow-x-auto snap-x snap-mandatory scroll-smooth motion-reduce:scroll-auto [scrollbar-width:none]"
      >
        {fotos.map((id, i) => (
          <img
            key={id}
            src={urlFoto(id)}
            alt={`${nombre}, foto ${i + 1} de ${fotos.length}`}
            loading="lazy"
            draggable={false}
            onClick={onFoto && (() => onFoto(i))}
            className={`w-full h-full shrink-0 snap-center object-cover ${onFoto ? 'cursor-pointer' : ''}`}
          />
        ))}
      </div>
      {fotos.length > 1 && (
        <>
          <button type="button" onClick={() => mover(-1)} aria-label="Foto anterior" className={`${flechaCls} left-2`}><ChevronLeft className="w-5 h-5" /></button>
          <button type="button" onClick={() => mover(1)} aria-label="Foto siguiente" className={`${flechaCls} right-2`}><ChevronRight className="w-5 h-5" /></button>
          <div aria-hidden="true" className="absolute bottom-2 left-1/2 -translate-x-1/2 flex gap-1.5 px-2 py-1.5 rounded-full bg-black/45 pointer-events-none">
            {fotos.map((id, i) => <span key={id} className={`w-1.5 h-1.5 rounded-full ${i === actual ? 'bg-white' : 'bg-white/45'}`} />)}
          </div>
        </>
      )}
    </div>
  );
};
