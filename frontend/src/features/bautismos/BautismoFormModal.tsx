import React, { useState } from 'react';
import { Plus, Save } from 'lucide-react';
import type { BautismoPayload, LibroSacramental, PartidaBautismo, PersonaRef } from '../../domain/types';
import { PersonaSelector } from './PersonaSelector';

const inputCls =
  'w-full p-2.5 rounded-xl bg-blue-50/50 dark:bg-slate-800 border border-blue-100 dark:border-slate-700 text-slate-900 dark:text-slate-100 uppercase';

type Rol = 'padre' | 'madre' | 'padrino' | 'madrina';

interface Props {
  libros: LibroSacramental[];
  bautismo?: PartidaBautismo | null; // presente = edición
  guardando: boolean;
  onClose: () => void;
  onSubmit: (data: BautismoPayload) => void;
}

const refDe = (id?: string | null): PersonaRef | null => (id ? { id } : null);

export const BautismoFormModal: React.FC<Props> = ({ libros, bautismo, guardando, onClose, onSubmit }) => {
  const p = bautismo?.partida_detalle;
  const [datos, setDatos] = useState<BautismoPayload>({
    libro: p?.libro || '',
    numero_folio: p?.numero_folio || '',
    numero_partida: p?.numero_partida || '',
    fecha_sacramento: p?.fecha_sacramento || new Date().toISOString().split('T')[0],
    sacerdote_celebrante: p?.sacerdote_celebrante || null,
    observaciones: p?.observaciones || '',
    hijo_legitimo: bautismo?.hijo_legitimo ?? true,
    bautizado: refDe(bautismo?.bautizado) as PersonaRef,
    padre: refDe(bautismo?.padre),
    madre: refDe(bautismo?.madre),
    padrino: refDe(bautismo?.padrino),
    madrina: refDe(bautismo?.madrina),
  });
  const [error, setError] = useState('');

  const set = <K extends keyof BautismoPayload>(campo: K, valor: BautismoPayload[K]) =>
    setDatos((d) => ({ ...d, [campo]: valor }));

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    if (!datos.bautizado) {
      setError('SELECCIONE O REGISTRE AL BAUTIZADO.');
      return;
    }
    setError('');
    onSubmit(datos);
  };

  const b = bautismo?.bautizado_detalle;
  const nombreBautizado = b ? `${b.nombres} ${b.apellido_paterno} ${b.apellido_materno || ''}`.trim() : null;
  const roles: { rol: Rol; label: string }[] = [
    { rol: 'padre', label: 'PADRE' },
    { rol: 'madre', label: 'MADRE' },
    { rol: 'padrino', label: 'PADRINO' },
    { rol: 'madrina', label: 'MADRINA' },
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm">
      <div className="w-full max-w-2xl max-h-[92vh] overflow-y-auto p-4 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-2xl space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
          <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center gap-2">
            <Plus className="w-4 h-4 text-blue-600" />
            {bautismo ? 'EDITAR PARTIDA DE BAUTISMO' : 'INSCRIPCIÓN DE PARTIDA DE BAUTISMO'}
          </h3>
          <button onClick={onClose} className="text-slate-400 font-bold text-sm cursor-pointer">✕</button>
        </div>

        <form onSubmit={enviar} className="space-y-3 text-xs uppercase font-bold">
          <div className="grid grid-cols-4 gap-3">
            <div className="col-span-2">
              <label className="text-[10px] text-slate-400 block mb-1">LIBRO DE BAUTISMOS *</label>
              <select required value={datos.libro} onChange={(e) => set('libro', e.target.value)} className={inputCls}>
                <option value="">SELECCIONE UN LIBRO</option>
                {libros.map((l) => (
                  <option key={l.id} value={l.id}>
                    LIBRO {l.numero_libro} · {l.capilla_nombre} ({l.estado})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-[10px] text-slate-400 block mb-1">FOLIO *</label>
              <input required value={datos.numero_folio} onChange={(e) => set('numero_folio', e.target.value.toUpperCase())} className={inputCls} />
            </div>
            <div>
              <label className="text-[10px] text-slate-400 block mb-1">PARTIDA *</label>
              <input required value={datos.numero_partida} onChange={(e) => set('numero_partida', e.target.value.toUpperCase())} className={inputCls} />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-[10px] text-slate-400 block mb-1">FECHA DEL BAUTISMO *</label>
              <input type="date" required value={datos.fecha_sacramento} onChange={(e) => set('fecha_sacramento', e.target.value)} className={inputCls} />
            </div>
            <PersonaSelector
              label="SACERDOTE CELEBRANTE"
              value={refDe(datos.sacerdote_celebrante)}
              nombreInicial={p?.sacerdote_nombre}
              permitirNueva={false}
              onChange={(ref) => set('sacerdote_celebrante', ref && 'id' in ref ? ref.id : null)}
            />
          </div>

          <PersonaSelector
            label="BAUTIZADO"
            required
            datosNacimiento
            value={datos.bautizado}
            nombreInicial={nombreBautizado}
            onChange={(ref) => set('bautizado', ref as PersonaRef)}
          />

          <div className="grid grid-cols-2 gap-3">
            {roles.map(({ rol, label }) => (
              <PersonaSelector
                key={rol}
                label={label}
                value={datos[rol] || null}
                nombreInicial={bautismo?.[`${rol}_nombre`]}
                onChange={(ref) => set(rol, ref)}
              />
            ))}
          </div>

          <div className="grid grid-cols-4 gap-3 items-end">
            <div className="col-span-3">
              <label className="text-[10px] text-slate-400 block mb-1">OBSERVACIONES</label>
              <input value={datos.observaciones || ''} onChange={(e) => set('observaciones', e.target.value.toUpperCase())} className={inputCls} />
            </div>
            <label className="flex items-center gap-2 p-2.5 text-slate-600 dark:text-slate-300">
              <input type="checkbox" checked={datos.hijo_legitimo} onChange={(e) => set('hijo_legitimo', e.target.checked)} />
              HIJO LEGÍTIMO
            </label>
          </div>

          {error && <p className="text-rose-600">{error}</p>}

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
