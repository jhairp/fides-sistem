import React from 'react';
import type { LibroSacramental, Persona, PersonaNombre, SacerdoteRef } from '../../domain/types';
import { inputCls, labelCls, nombreVacio } from './utils';
import { SelectBuscador } from '../../components/common/SelectBuscador';

/** Sacerdote de la lista o nuevo (solo nombre): evita duplicarlo en cada partida. */
export const SacerdoteSelect: React.FC<{
  label: string;
  sacerdotes: Persona[];
  value: SacerdoteRef | null;
  onChange: (v: SacerdoteRef | null) => void;
}> = ({ label, sacerdotes, value, onChange }) => {
  const nuevo = !!value && 'nueva' in value;
  const actual = value && 'id' in value ? value.id : nuevo ? '__nuevo' : '';
  return (
    <div>
      <label className={labelCls}>{label}</label>
      <SelectBuscador
        value={actual}
        onChange={(v) => onChange(v === '' ? null : v === '__nuevo' ? { nueva: nombreVacio() } : { id: v })}
        className={inputCls}
        placeholder="— SIN REGISTRAR —"
        opciones={[
          ...sacerdotes.map((s) => ({ value: s.id || '', label: s.nombre_completo || '' })),
          { value: '__nuevo', label: '+ REGISTRAR NUEVO SACERDOTE' },
        ]}
      />
      {nuevo && (
        <input
          required
          autoFocus
          placeholder="NOMBRE COMPLETO (EJ. P. JUAN PEREZ)"
          value={value.nueva.nombres}
          onChange={(e) => onChange({ nueva: { nombres: e.target.value.toUpperCase() } })}
          className={`${inputCls} mt-2`}
        />
      )}
    </div>
  );
};

/** Selector de libro (solo el número) con botón para crear uno nuevo. */
export const LibroSelect: React.FC<{
  label: string;
  libros: LibroSacramental[];
  value: string;
  onChange: (id: string) => void;
  onNuevoLibro: () => void;
}> = ({ label, libros, value, onChange, onNuevoLibro }) => (
  <div>
    <label className={labelCls}>{label} *</label>
    <div className="flex gap-2">
      <div className="flex-1">
        <SelectBuscador required value={value} onChange={onChange} className={inputCls} placeholder="SELECCIONE UN LIBRO"
          opciones={libros.map((l) => ({ value: l.id, label: `LIBRO ${l.numero_libro}` }))} />
      </div>
      <button
        type="button"
        onClick={onNuevoLibro}
        title="Crear un libro nuevo en su capilla"
        className="px-3 rounded-xl bg-blue-50 dark:bg-slate-800 border border-blue-200 dark:border-slate-700 text-blue-700 dark:text-blue-300 hover:bg-blue-600 hover:text-white cursor-pointer whitespace-nowrap"
      >
        + LIBRO
      </button>
    </div>
  </div>
);

/** Persona registrada solo con nombre (padres, padrinos, testigos). */
export const NombreFieldset: React.FC<{
  label: string;
  value?: PersonaNombre | null;
  onChange: (v: PersonaNombre) => void;
}> = ({ label, value, onChange }) => (
  <fieldset className="p-3 rounded-xl border border-slate-100 dark:border-slate-800">
    <legend className="px-1 text-slate-500">{label}</legend>
    <div className="grid grid-cols-3 gap-2">
      {(['nombres', 'apellido_paterno', 'apellido_materno'] as const).map((campo) => (
        <input
          key={campo}
          placeholder={campo === 'nombres' ? 'NOMBRES' : campo === 'apellido_paterno' ? 'AP. PATERNO' : 'AP. MATERNO'}
          value={value?.[campo] || ''}
          onChange={(e) => onChange({ ...nombreVacio(value), [campo]: e.target.value.toUpperCase() })}
          className={inputCls}
        />
      ))}
    </div>
  </fieldset>
);
