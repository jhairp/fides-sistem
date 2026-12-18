import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Check, ChevronDown, Search, X } from 'lucide-react';

export interface OpcionSelect {
  value: string;
  label: string;
}

/** Con más de este número de opciones el selector muestra buscador; con menos es un select simple. */
const LIMITE_SELECT_SIMPLE = 6;

const normalizar = (t: string) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase();

const filtrar = (opciones: OpcionSelect[], q: string) => {
  const n = normalizar(q.trim());
  return n ? opciones.filter((o) => normalizar(o.label).includes(n)) : opciones;
};

/** Cierra el desplegable al hacer clic fuera. */
const useClicFuera = (ref: React.RefObject<HTMLDivElement | null>, abierto: boolean, cerrar: () => void) => {
  useEffect(() => {
    if (!abierto) return;
    const alPulsar = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) cerrar();
    };
    document.addEventListener('mousedown', alPulsar);
    return () => document.removeEventListener('mousedown', alPulsar);
  }, [ref, abierto, cerrar]);
};

const panelCls = 'absolute z-50 mt-1 w-full min-w-56 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 shadow-xl p-1.5 normal-case';
const buscadorCls = 'w-full pl-7 pr-2 py-1.5 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-semibold uppercase text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-600';
// Cada fila mide 2rem: como máximo 5 visibles a la vez, el resto con scroll
const listaCls = 'mt-1.5 max-h-40 overflow-y-auto';
const filaCls = 'w-full h-8 px-2 flex items-center gap-2 rounded-lg text-left text-xs font-bold uppercase truncate cursor-pointer';

const Buscador: React.FC<{ q: string; setQ: (v: string) => void; onEnter: () => void; onEscape: () => void }> = ({ q, setQ, onEnter, onEscape }) => (
  <div className="relative">
    <Search className="w-3.5 h-3.5 absolute left-2 top-2 text-slate-400" />
    <input
      autoFocus
      value={q}
      onChange={(e) => setQ(e.target.value)}
      onKeyDown={(e) => {
        if (e.key === 'Enter') { e.preventDefault(); onEnter(); }
        if (e.key === 'Escape') onEscape();
      }}
      placeholder="BUSCAR..."
      className={buscadorCls}
    />
  </div>
);

interface Props {
  value: string;
  onChange: (value: string) => void;
  opciones: OpcionSelect[];
  /** Texto de la opción vacía ('' = sin opción vacía) */
  placeholder?: string;
  className?: string;
  required?: boolean;
  disabled?: boolean;
  title?: string;
}

/**
 * Selector reutilizable: con 6 opciones o menos es un <select> nativo; con más, un desplegable
 * con buscador que muestra como máximo 5 opciones a la vez (con scroll).
 */
export const SelectBuscador: React.FC<Props> = ({ value, onChange, opciones, placeholder = '', className = '', required, disabled, title }) => {
  const [abierto, setAbierto] = useState(false);
  const [q, setQ] = useState('');
  const ref = useRef<HTMLDivElement>(null);
  const todas = useMemo(() => (placeholder ? [{ value: '', label: placeholder }, ...opciones] : opciones), [opciones, placeholder]);
  const visibles = useMemo(() => filtrar(todas, q), [todas, q]);
  const cerrar = () => { setAbierto(false); setQ(''); };
  useClicFuera(ref, abierto, cerrar);

  if (opciones.length <= LIMITE_SELECT_SIMPLE) {
    return (
      <select value={value} onChange={(e) => onChange(e.target.value)} className={className} required={required} disabled={disabled} title={title}>
        {todas.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    );
  }

  const elegir = (v: string) => { onChange(v); cerrar(); };
  const actual = todas.find((o) => o.value === value);
  return (
    <div ref={ref} className="relative">
      <button type="button" disabled={disabled} title={title || actual?.label} onClick={() => (abierto ? cerrar() : setAbierto(true))}
        className={`${className} flex items-center justify-between gap-2 text-left cursor-pointer disabled:opacity-60`}>
        <span className="truncate">{actual?.label || placeholder || 'SELECCIONE...'}</span>
        <ChevronDown className={`w-3.5 h-3.5 shrink-0 text-slate-400 transition-transform ${abierto ? 'rotate-180' : ''}`} />
      </button>
      {/* Para la validación nativa del formulario (required) */}
      {required && <input tabIndex={-1} required value={value} onChange={() => undefined} className="absolute inset-x-0 bottom-0 h-0 opacity-0 pointer-events-none" />}
      {abierto && (
        <div className={panelCls}>
          <Buscador q={q} setQ={setQ} onEnter={() => visibles[0] && elegir(visibles[0].value)} onEscape={cerrar} />
          <div className={listaCls}>
            {visibles.length === 0 && <p className="h-8 px-2 flex items-center text-xs text-slate-400">SIN RESULTADOS</p>}
            {visibles.map((o) => (
              <button key={o.value || '__vacio'} type="button" onClick={() => elegir(o.value)} title={o.label}
                className={`${filaCls} ${o.value === value ? 'bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300' : 'text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800'}`}>
                <span className="truncate">{o.label}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

interface MultipleProps {
  values: string[];
  onChange: (values: string[]) => void;
  opciones: OpcionSelect[];
  placeholder?: string;
  className?: string;
}

/** Selección múltiple con el mismo criterio: casillas con buscador y máximo 5 visibles si hay más de 6 opciones. */
export const SelectBuscadorMultiple: React.FC<MultipleProps> = ({ values, onChange, opciones, placeholder = 'SELECCIONE...', className = '' }) => {
  const [abierto, setAbierto] = useState(false);
  const [q, setQ] = useState('');
  const ref = useRef<HTMLDivElement>(null);
  const visibles = useMemo(() => filtrar(opciones, q), [opciones, q]);
  const cerrar = () => { setAbierto(false); setQ(''); };
  useClicFuera(ref, abierto, cerrar);
  const alternar = (v: string) => onChange(values.includes(v) ? values.filter((x) => x !== v) : [...values, v]);
  const casilla = (o: OpcionSelect) => (
    <button key={o.value} type="button" onClick={() => alternar(o.value)} title={o.label}
      className={`${filaCls} text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800`}>
      <span className={`w-4 h-4 shrink-0 rounded border flex items-center justify-center ${values.includes(o.value) ? 'bg-blue-600 border-blue-600 text-white' : 'border-slate-300 dark:border-slate-600'}`}>
        {values.includes(o.value) && <Check className="w-3 h-3" />}
      </span>
      <span className="truncate">{o.label}</span>
    </button>
  );

  if (opciones.length <= LIMITE_SELECT_SIMPLE) {
    return <div className={`grid grid-cols-2 gap-1 p-1.5 rounded-xl border border-slate-200 dark:border-slate-700 ${className}`}>{opciones.map(casilla)}</div>;
  }

  const elegidas = opciones.filter((o) => values.includes(o.value));
  return (
    <div ref={ref} className="relative">
      <div className={`${className} min-h-10 flex flex-wrap items-center gap-1 cursor-pointer`} onClick={() => !abierto && setAbierto(true)}>
        {elegidas.length === 0 && <span className="text-slate-400 text-xs font-bold uppercase">{placeholder}</span>}
        {elegidas.map((o) => (
          <span key={o.value} className="flex items-center gap-1 px-2 py-0.5 rounded-lg bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-300 text-[10px] font-bold uppercase">
            {o.label}
            <button type="button" onClick={(e) => { e.stopPropagation(); alternar(o.value); }} className="cursor-pointer" title="Quitar"><X className="w-3 h-3" /></button>
          </span>
        ))}
        <ChevronDown className="w-3.5 h-3.5 ml-auto text-slate-400" />
      </div>
      {abierto && (
        <div className={panelCls}>
          <Buscador q={q} setQ={setQ} onEnter={() => visibles[0] && alternar(visibles[0].value)} onEscape={cerrar} />
          <div className={listaCls}>
            {visibles.length === 0 && <p className="h-8 px-2 flex items-center text-xs text-slate-400">SIN RESULTADOS</p>}
            {visibles.map(casilla)}
          </div>
        </div>
      )}
    </div>
  );
};
