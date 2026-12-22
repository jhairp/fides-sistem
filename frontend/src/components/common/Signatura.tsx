import React from 'react';

interface SignaturaProps {
  libro?: string | number | null;
  folio?: string | number | null;
  partida?: string | number | null;
}

/** Libro, folio y partida en una sola pieza. */
export const Signatura: React.FC<SignaturaProps> = ({ libro, folio, partida }) => {
  const celda = 'min-w-11 px-2.5 grid place-items-center';
  const partes = [
    { rotulo: 'Libro', valor: libro, clase: 'bg-azul text-white' },
    { rotulo: 'Folio', valor: folio, clase: 'bg-cielo text-texto dark:bg-slate-800 dark:text-slate-100' },
    { rotulo: 'Partida', valor: partida, clase: 'bg-cielo text-texto dark:bg-slate-800 dark:text-slate-100' },
  ];
  return (
    <span className="inline-flex h-9 gap-px rounded-md overflow-hidden font-titulo font-extrabold text-xl leading-none lining-nums tabular-nums">
      {partes.map(({ rotulo, valor, clase }) => (
        <span key={rotulo} className={`${celda} ${clase}`} title={rotulo}>
          <span>
            <span className="sr-only">{rotulo} </span>
            {valor || '—'}
          </span>
        </span>
      ))}
    </span>
  );
};
