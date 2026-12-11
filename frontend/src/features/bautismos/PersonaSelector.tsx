import React, { useEffect, useState } from 'react';
import { Search, UserPlus, X } from 'lucide-react';
import type { Persona, PersonaRef } from '../../domain/types';
import { bautismosService } from '../../services/bautismos';

const inputCls =
  'w-full p-2.5 rounded-xl bg-blue-50/50 dark:bg-slate-800 border border-blue-100 dark:border-slate-700 text-slate-900 dark:text-slate-100 uppercase';

interface Props {
  label: string;
  value: PersonaRef | null;
  nombreInicial?: string | null;
  onChange: (ref: PersonaRef | null) => void;
  required?: boolean;
  permitirNueva?: boolean;
  datosNacimiento?: boolean;
}

const nombreDe = (p: Persona) =>
  p.nombre_completo || `${p.nombres} ${p.apellido_paterno} ${p.apellido_materno || ''}`.trim();

/**
 * Elige una persona existente (búsqueda por nombre o CI) o registra una nueva de forma explícita.
 * Nunca se fusionan personas por coincidencia de nombre.
 */
export const PersonaSelector: React.FC<Props> = ({
  label, value, nombreInicial, onChange, required, permitirNueva = true, datosNacimiento,
}) => {
  const [texto, setTexto] = useState('');
  const [resultados, setResultados] = useState<Persona[]>([]);
  const [nombreSel, setNombreSel] = useState(nombreInicial || '');

  useEffect(() => {
    if (texto.trim().length < 3) return;
    const t = setTimeout(() => {
      bautismosService.buscarPersonas(texto.trim()).then(setResultados).catch(() => setResultados([]));
    }, 350);
    return () => clearTimeout(t);
  }, [texto]);

  const limpiar = () => {
    onChange(null);
    setNombreSel('');
    setTexto('');
    setResultados([]);
  };

  const titulo = (
    <label className="text-[10px] text-slate-400 block mb-1">
      {label} {required && '*'}
    </label>
  );

  if (value && 'id' in value) {
    return (
      <div>
        {titulo}
        <div className="flex items-center justify-between p-2.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-900 text-emerald-800 dark:text-emerald-300">
          <span>{nombreSel || 'PERSONA SELECCIONADA'}</span>
          <button type="button" onClick={limpiar} title="Cambiar persona" className="cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>
    );
  }

  if (value && 'nueva' in value) {
    const p = value.nueva;
    const set = (campo: keyof Persona, v: string) =>
      onChange({ nueva: { ...p, [campo]: v || undefined } as Persona });
    return (
      <div className="space-y-2 p-2.5 rounded-xl border border-dashed border-blue-200 dark:border-slate-700">
        <div className="flex items-center justify-between">
          {titulo}
          <button type="button" onClick={limpiar} className="text-[10px] text-rose-600 cursor-pointer">
            CANCELAR NUEVA
          </button>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <input required placeholder="NOMBRES *" value={p.nombres || ''} onChange={(e) => set('nombres', e.target.value)} className={inputCls} />
          <input required placeholder="APELLIDO PATERNO *" value={p.apellido_paterno || ''} onChange={(e) => set('apellido_paterno', e.target.value)} className={inputCls} />
          <input placeholder="APELLIDO MATERNO" value={p.apellido_materno || ''} onChange={(e) => set('apellido_materno', e.target.value)} className={inputCls} />
          <input placeholder="CI" value={p.ci || ''} onChange={(e) => set('ci', e.target.value)} className={inputCls} />
          {datosNacimiento && (
            <>
              <input type="date" title="Fecha de nacimiento" value={p.fecha_nacimiento || ''} onChange={(e) => set('fecha_nacimiento', e.target.value)} className={inputCls} />
              <select value={p.sexo || ''} onChange={(e) => set('sexo', e.target.value)} className={inputCls}>
                <option value="">SEXO</option>
                <option value="M">MASCULINO</option>
                <option value="F">FEMENINO</option>
              </select>
            </>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="relative">
      {titulo}
      <div className="flex gap-2">
        <div className="relative flex-1">
          <Search className="w-3.5 h-3.5 absolute left-2.5 top-3 text-slate-400" />
          <input
            required={required}
            placeholder="BUSCAR POR NOMBRE O CI (MÍN. 3 LETRAS)"
            value={texto}
            onChange={(e) => {
              setTexto(e.target.value.toUpperCase());
              if (e.target.value.trim().length < 3) setResultados([]);
            }}
            className={`${inputCls} pl-8`}
          />
        </div>
        {permitirNueva && (
          <button
            type="button"
            title="Registrar persona nueva"
            onClick={() => onChange({ nueva: { nombres: '', apellido_paterno: '' } })}
            className="px-3 rounded-xl bg-blue-600 hover:bg-blue-500 text-white cursor-pointer"
          >
            <UserPlus className="w-4 h-4" />
          </button>
        )}
      </div>
      {resultados.length > 0 && (
        <ul className="absolute z-10 mt-1 w-full max-h-48 overflow-auto rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-lg">
          {resultados.map((p) => (
            <li key={p.id}>
              <button
                type="button"
                onClick={() => {
                  onChange({ id: p.id as string });
                  setNombreSel(nombreDe(p));
                  setResultados([]);
                }}
                className="w-full text-left px-3 py-2 hover:bg-blue-50 dark:hover:bg-slate-700 cursor-pointer"
              >
                {nombreDe(p)} {p.ci && <span className="text-slate-400">· CI {p.ci}</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};
