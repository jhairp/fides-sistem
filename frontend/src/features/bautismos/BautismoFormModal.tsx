import React, { useState } from 'react';
import { Plus, Save } from 'lucide-react';
import type {
  BautismoPayload,
  BautizadoDatos,
  LibroSacramental,
  PartidaBautismo,
  Persona,
  PersonaNombre,
  SacerdoteRef,
} from '../../domain/types';
import { inputCls } from './utils';

const labelCls = 'text-[10px] text-slate-400 block mb-1';

type Rol = 'padre' | 'madre' | 'padrino' | 'madrina';
const ROLES: { rol: Rol; label: string }[] = [
  { rol: 'padre', label: 'PADRE' },
  { rol: 'madre', label: 'MADRE' },
  { rol: 'padrino', label: 'PADRINO' },
  { rol: 'madrina', label: 'MADRINA' },
];

interface Props {
  libros: LibroSacramental[];
  sacerdotes: Persona[];
  bautismo?: PartidaBautismo | null; // presente = edición
  guardando: boolean;
  onClose: () => void;
  onSubmit: (data: BautismoPayload) => void;
  onNuevoLibro: () => void;
}

const nombre = (p?: PersonaNombre | null): PersonaNombre => ({
  nombres: p?.nombres || '',
  apellido_paterno: p?.apellido_paterno || '',
  apellido_materno: p?.apellido_materno || '',
});

/** Sacerdote de la lista o nuevo (solo nombre): evita duplicarlo en cada partida. */
const SacerdoteSelect: React.FC<{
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
      <select
        value={actual}
        onChange={(e) => {
          const v = e.target.value;
          onChange(v === '' ? null : v === '__nuevo' ? { nueva: nombre() } : { id: v });
        }}
        className={inputCls}
      >
        <option value="">— SIN REGISTRAR —</option>
        {sacerdotes.map((s) => (
          <option key={s.id} value={s.id}>{s.nombre_completo}</option>
        ))}
        <option value="__nuevo">+ REGISTRAR NUEVO SACERDOTE</option>
      </select>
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

export const BautismoFormModal: React.FC<Props> = ({
  libros, sacerdotes, bautismo, guardando, onClose, onSubmit, onNuevoLibro,
}) => {
  const p = bautismo?.partida_detalle;
  const b = bautismo?.bautizado_detalle;
  const [datos, setDatos] = useState<BautismoPayload>({
    libro: p?.libro || '',
    numero_folio: p?.numero_folio || '',
    numero_partida: p?.numero_partida || '',
    fecha_sacramento: p?.fecha_sacramento || new Date().toISOString().split('T')[0],
    sacerdote_celebrante: p?.sacerdote_celebrante ? { id: p.sacerdote_celebrante } : null,
    sacerdote_certificador: p?.sacerdote_certificador ? { id: p.sacerdote_certificador } : null,
    observaciones: p?.observaciones || '',
    hijo_legitimo: bautismo?.hijo_legitimo ?? true,
    bautizado: {
      ...nombre(b),
      ci: b?.ci || '',
      sexo: b?.sexo || '',
      fecha_nacimiento: b?.fecha_nacimiento || '',
      lugar_nacimiento: b?.lugar_nacimiento || '',
      reg_civil_oficialia: b?.reg_civil_oficialia || '',
      reg_civil_libro: b?.reg_civil_libro || '',
      reg_civil_partida: b?.reg_civil_partida || '',
    } as BautizadoDatos,
    padre: nombre(bautismo?.padre_detalle),
    madre: nombre(bautismo?.madre_detalle),
    padrino: nombre(bautismo?.padrino_detalle),
    madrina: nombre(bautismo?.madrina_detalle),
  });

  const set = <K extends keyof BautismoPayload>(campo: K, valor: BautismoPayload[K]) =>
    setDatos((d) => ({ ...d, [campo]: valor }));
  const setB = (campo: keyof BautizadoDatos, valor: string) =>
    setDatos((d) => ({ ...d, bautizado: { ...d.bautizado, [campo]: valor } }));
  const setRol = (rol: Rol, campo: keyof PersonaNombre, valor: string) =>
    setDatos((d) => ({ ...d, [rol]: { ...nombre(d[rol]), [campo]: valor.toUpperCase() } }));

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(datos);
  };

  const campoB = (campo: keyof BautizadoDatos, label: string, required = false) => (
    <div>
      <label className={labelCls}>{label}{required && ' *'}</label>
      <input
        required={required}
        value={(datos.bautizado[campo] as string) || ''}
        onChange={(e) => setB(campo, e.target.value.toUpperCase())}
        className={inputCls}
      />
    </div>
  );

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm">
      <div className="w-full max-w-3xl max-h-[92vh] overflow-y-auto p-4 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-2xl space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
          <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center gap-2">
            <Plus className="w-4 h-4 text-blue-600" />
            {bautismo ? 'EDITAR PARTIDA DE BAUTISMO' : 'INSCRIPCIÓN DE PARTIDA DE BAUTISMO'}
          </h3>
          <button onClick={onClose} className="text-slate-400 font-bold text-sm cursor-pointer">✕</button>
        </div>

        <form onSubmit={enviar} className="space-y-4 text-xs uppercase font-bold">
          <div className="grid grid-cols-4 gap-3">
            <div className="col-span-2">
              <label className={labelCls}>LIBRO DE BAUTISMOS *</label>
              <div className="flex gap-2">
                <select required value={datos.libro} onChange={(e) => set('libro', e.target.value)} className={inputCls}>
                  <option value="">SELECCIONE UN LIBRO</option>
                  {libros.map((l) => (
                    <option key={l.id} value={l.id}>LIBRO {l.numero_libro}</option>
                  ))}
                </select>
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
            <div>
              <label className={labelCls}>FOLIO *</label>
              <input required value={datos.numero_folio} onChange={(e) => set('numero_folio', e.target.value.toUpperCase())} className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>PARTIDA *</label>
              <input required value={datos.numero_partida} onChange={(e) => set('numero_partida', e.target.value.toUpperCase())} className={inputCls} />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className={labelCls}>FECHA DEL BAUTISMO *</label>
              <input type="date" required value={datos.fecha_sacramento} onChange={(e) => set('fecha_sacramento', e.target.value)} className={inputCls} />
            </div>
            <SacerdoteSelect label="SACERDOTE CELEBRANTE" sacerdotes={sacerdotes}
              value={datos.sacerdote_celebrante || null} onChange={(v) => set('sacerdote_celebrante', v)} />
            <SacerdoteSelect label="SACERDOTE QUE CERTIFICA" sacerdotes={sacerdotes}
              value={datos.sacerdote_certificador || null} onChange={(v) => set('sacerdote_certificador', v)} />
          </div>

          <fieldset className="p-3 rounded-xl border border-blue-100 dark:border-slate-700 space-y-3">
            <legend className="px-1 text-blue-600 dark:text-blue-400">BAUTIZADO</legend>
            <div className="grid grid-cols-3 gap-3">
              {campoB('nombres', 'NOMBRES', true)}
              {campoB('apellido_paterno', 'APELLIDO PATERNO', true)}
              {campoB('apellido_materno', 'APELLIDO MATERNO')}
            </div>
            <div className="grid grid-cols-4 gap-3">
              {campoB('ci', 'CI', true)}
              <div>
                <label className={labelCls}>SEXO *</label>
                <select required value={datos.bautizado.sexo} onChange={(e) => setB('sexo', e.target.value)} className={inputCls}>
                  <option value="">—</option>
                  <option value="M">MASCULINO</option>
                  <option value="F">FEMENINO</option>
                </select>
              </div>
              <div>
                <label className={labelCls}>FECHA DE NACIMIENTO</label>
                <input type="date" value={datos.bautizado.fecha_nacimiento || ''} onChange={(e) => setB('fecha_nacimiento', e.target.value)} className={inputCls} />
              </div>
              {campoB('lugar_nacimiento', 'LUGAR DE NACIMIENTO')}
            </div>
            <div className="grid grid-cols-3 gap-3">
              {campoB('reg_civil_oficialia', 'OFICIALÍA REG. CIVIL')}
              {campoB('reg_civil_libro', 'LIBRO REG. CIVIL')}
              {campoB('reg_civil_partida', 'PARTIDA REG. CIVIL')}
            </div>
          </fieldset>

          <div className="grid grid-cols-2 gap-3">
            {ROLES.map(({ rol, label }) => (
              <fieldset key={rol} className="p-3 rounded-xl border border-slate-100 dark:border-slate-800">
                <legend className="px-1 text-slate-500">{label}</legend>
                <div className="grid grid-cols-3 gap-2">
                  {(['nombres', 'apellido_paterno', 'apellido_materno'] as const).map((campo) => (
                    <input
                      key={campo}
                      placeholder={campo === 'nombres' ? 'NOMBRES' : campo === 'apellido_paterno' ? 'AP. PATERNO' : 'AP. MATERNO'}
                      value={datos[rol]?.[campo] || ''}
                      onChange={(e) => setRol(rol, campo, e.target.value)}
                      className={inputCls}
                    />
                  ))}
                </div>
              </fieldset>
            ))}
          </div>

          <div className="grid grid-cols-4 gap-3 items-end">
            <div className="col-span-3">
              <label className={labelCls}>NOTAS MARGINALES</label>
              <textarea rows={2} value={datos.observaciones || ''} onChange={(e) => set('observaciones', e.target.value.toUpperCase())} className={inputCls} />
            </div>
            <label className="flex items-center gap-2 p-2.5 text-slate-600 dark:text-slate-300">
              <input type="checkbox" checked={datos.hijo_legitimo} onChange={(e) => set('hijo_legitimo', e.target.checked)} />
              HIJO LEGÍTIMO
            </label>
          </div>

          <div className="pt-3 flex justify-end space-x-2">
            <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-bold cursor-pointer">
              CANCELAR
            </button>
            <button
              type="submit"
              disabled={guardando}
              className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-black cursor-pointer flex items-center gap-2"
            >
              <Save className="w-4 h-4" />
              {guardando ? 'GUARDANDO...' : 'GUARDAR PARTIDA'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
