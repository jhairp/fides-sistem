import React, { useState } from 'react';
import { AlertTriangle, Save, User } from 'lucide-react';
import type { Persona } from '../../domain/types';
import { personasService } from '../../services/personas';
import { fechaDMY, inputCls, labelCls, nombreDe } from '../partidas/utils';

interface Props {
  persona?: Persona | null; // presente = edición
  guardando: boolean;
  onClose: () => void;
  onSubmit: (p: Persona) => void;
}

export const PersonaFormModal: React.FC<Props> = ({ persona, guardando, onClose, onSubmit }) => {
  const [datos, setDatos] = useState<Persona>({
    id: persona?.id,
    nombres: persona?.nombres || '',
    apellido_paterno: persona?.apellido_paterno || '',
    apellido_materno: persona?.apellido_materno || '',
    ci: persona?.ci || '',
    fecha_nacimiento: persona?.fecha_nacimiento || '',
    lugar_nacimiento: persona?.lugar_nacimiento || '',
    sexo: persona?.sexo,
    estado: persona?.estado || 'ACTIVO',
  });
  // Posibles duplicados encontrados; si el usuario confirma, se guarda igual (nunca se fusiona)
  const [duplicados, setDuplicados] = useState<Persona[] | null>(null);
  const [revisando, setRevisando] = useState(false);

  const set = (k: keyof Persona, v: string) => {
    setDatos((d) => ({ ...d, [k]: v }));
    setDuplicados(null);
  };

  const enviar = async (e: React.FormEvent) => {
    e.preventDefault();
    if (duplicados !== null) {
      onSubmit(datos); // ya vio el aviso y confirma
      return;
    }
    setRevisando(true);
    try {
      const encontrados = await personasService.posiblesDuplicados(datos);
      if (encontrados.length) {
        setDuplicados(encontrados);
        return;
      }
    } catch {
      // si la revisión falla no se bloquea el guardado
    } finally {
      setRevisando(false);
    }
    onSubmit(datos);
  };

  const texto = (k: keyof Persona, label: string, required = false) => (
    <div>
      <label className={labelCls}>{label}{required && ' *'}</label>
      <input required={required} value={(datos[k] as string) || ''} onChange={(e) => set(k, e.target.value.toUpperCase())} className={inputCls} />
    </div>
  );

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <form onSubmit={enviar} className="relative w-full max-w-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 space-y-4 text-xs uppercase font-bold">
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <User className="w-4 h-4 text-blue-600" /> {persona ? 'EDITAR PERSONA' : 'REGISTRAR PERSONA'}
        </h3>
        <div className="grid grid-cols-3 gap-3">
          {texto('nombres', 'NOMBRES', true)}
          {texto('apellido_paterno', 'APELLIDO PATERNO', true)}
          {texto('apellido_materno', 'APELLIDO MATERNO')}
        </div>
        <div className="grid grid-cols-4 gap-3">
          {texto('ci', 'CI')}
          <div>
            <label className={labelCls}>SEXO</label>
            <select value={datos.sexo || ''} onChange={(e) => set('sexo', e.target.value)} className={inputCls}>
              <option value="">—</option>
              <option value="M">MASCULINO</option>
              <option value="F">FEMENINO</option>
            </select>
          </div>
          <div>
            <label className={labelCls}>FECHA DE NACIMIENTO</label>
            <input type="date" value={datos.fecha_nacimiento || ''} onChange={(e) => set('fecha_nacimiento', e.target.value)} className={inputCls} />
          </div>
          {texto('lugar_nacimiento', 'LUGAR DE NACIMIENTO')}
        </div>
        {persona && persona.estado !== 'INACTIVO' && (
          <div className="w-1/3">
            <label className={labelCls}>ESTADO</label>
            <select value={datos.estado} onChange={(e) => set('estado', e.target.value)} className={inputCls}>
              <option value="ACTIVO">ACTIVO</option>
              <option value="FALLECIDO">FALLECIDO</option>
            </select>
          </div>
        )}

        {duplicados && (
          <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-300 space-y-1">
            <p className="flex items-center gap-2"><AlertTriangle className="w-4 h-4" /> POSIBLE PERSONA DUPLICADA. REVISE ANTES DE GUARDAR:</p>
            <ul className="pl-6 list-disc font-semibold">
              {duplicados.map((d) => (
                <li key={d.id}>{nombreDe(d)} · CI {d.ci || '—'} · NAC. {fechaDMY(d.fecha_nacimiento) || '—'} · {d.estado}</li>
              ))}
            </ul>
            <p className="normal-case font-normal">Si es otra persona, pulse "Guardar de todos modos". El sistema nunca fusiona fichas.</p>
          </div>
        )}

        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">CANCELAR</button>
          <button type="submit" disabled={guardando || revisando} className="px-5 py-2 text-sm font-bold rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white shadow-md flex items-center gap-2 cursor-pointer">
            <Save className="w-4 h-4" />
            {guardando || revisando ? 'GUARDANDO...' : duplicados ? 'GUARDAR DE TODOS MODOS' : 'GUARDAR'}
          </button>
        </div>
      </form>
    </div>
  );
};
