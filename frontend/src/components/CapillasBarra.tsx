import React, { useState } from 'react';
import { ChevronDown, Church } from 'lucide-react';

const piezaCls = 'h-10 max-w-full flex items-center gap-2.5 pl-1.5 pr-4 rounded-full bg-white/15 text-white';

/** Capillas de la persona, al centro de la barra superior. Con más de una, abre la lista. Solo informa: no cambia la jurisdicción. */
export const CapillasBarra: React.FC<{ capillas: string[] }> = ({ capillas }) => {
  const [abierto, setAbierto] = useState(false);
  if (!capillas.length) return null;

  const contenido = (
    <>
      <span className="w-7 h-7 grid place-items-center shrink-0 rounded-full bg-white text-azul">
        <Church className="w-4 h-4" />
      </span>
      <span className="truncate font-titulo text-lg font-extrabold leading-none">{capillas[0]}</span>
    </>
  );
  if (capillas.length === 1) return <p className={piezaCls}>{contenido}</p>;

  return (
    <div
      className="relative min-w-0"
      onKeyDown={(e) => e.key === 'Escape' && setAbierto(false)}
      onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setAbierto(false)}
    >
      <button
        type="button"
        onClick={() => setAbierto((a) => !a)}
        aria-expanded={abierto}
        className={`${piezaCls} hover:bg-white/25 transition-colors cursor-pointer`}
      >
        {contenido}
        <span className="shrink-0 text-sm">y {capillas.length - 1} más</span>
        <ChevronDown className={`w-4 h-4 shrink-0 transition-transform ${abierto ? 'rotate-180' : ''}`} />
      </button>
      {abierto && (
        <div className="absolute left-1/2 -translate-x-1/2 mt-3 w-72 p-4 rounded-xl bg-white dark:bg-slate-900 border border-linea dark:border-slate-800 shadow-xl text-texto dark:text-slate-100">
          <h2 className="font-titulo text-lg font-extrabold">Sus capillas</h2>
          <ul className="mt-2 max-h-72 overflow-y-auto divide-y divide-cielo dark:divide-slate-800 text-base">
            {capillas.map((nombre) => (
              <li key={nombre} className="py-2 flex items-center gap-2.5">
                <Church className="w-4 h-4 shrink-0 text-azul dark:text-blue-300" />
                {nombre}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};
