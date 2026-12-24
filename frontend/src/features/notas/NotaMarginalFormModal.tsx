import React, { useState } from 'react';
import { Save, StickyNote } from 'lucide-react';
import type { NotaMarginalPayload, TipoAnotacion } from '../../domain/types';
import { inputCls, labelCls } from '../partidas/utils';
import { SacerdoteSelect } from '../partidas/Campos';
import { BotonesPadre } from '../partidas/AgregarPadre';
import { useSacerdotes } from '../partidas/sacerdotes';
import { BautismoBuscador } from '../partidas/BautismoBuscador';

const TIPOS: { value: TipoAnotacion; label: string }[] = [
  { value: 'MATRIMONIO', label: 'MATRIMONIO' },
  { value: 'CONFIRMACION', label: 'CONFIRMACIÓN' },
  { value: 'ORDEN_SACERDOTAL', label: 'ORDEN SACERDOTAL' },
  { value: 'RECTIFICACION', label: 'RECTIFICACIÓN' },
  { value: 'NULIDAD', label: 'NULIDAD' },
];

interface Props {
  guardando: boolean;
  onClose: () => void;
  onSubmit: (data: NotaMarginalPayload) => void;
}

export const NotaMarginalFormModal: React.FC<Props> = ({ guardando, onClose, onSubmit }) => {
  const [datos, setDatos] = useState<NotaMarginalPayload>({
    partida_bautismo: '',
    tipo_anotacion: 'CONFIRMACION',
    descripcion: '',
    fecha_decreto: new Date().toISOString().split('T')[0],
    autorizado_por: null,
  });
  // Autoriza un sacerdote de la parroquia donde está el bautismo
  const [capilla, setCapilla] = useState<string | undefined>();
  const { sacerdotes, agregar: agregarSacerdote } = useSacerdotes(capilla);
  const set = <K extends keyof NotaMarginalPayload>(k: K, v: NotaMarginalPayload[K]) => setDatos((d) => ({ ...d, [k]: v }));

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <form
        onSubmit={(e) => { e.preventDefault(); onSubmit(datos); }}
        className="relative w-full max-w-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 space-y-4 text-xs uppercase font-bold"
      >
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <StickyNote className="w-4 h-4 text-blue-600" /> NUEVA NOTA MARGINAL
        </h3>
        <BautismoBuscador label="PARTIDA DE BAUTISMO" required value={datos.partida_bautismo || null}
          onChange={(id, b) => { set('partida_bautismo', id || ''); set('autorizado_por', null); setCapilla(b?.partida_detalle?.capilla); }} />
        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className={labelCls}>TIPO DE ANOTACIÓN *</label>
            <select value={datos.tipo_anotacion} onChange={(e) => set('tipo_anotacion', e.target.value as TipoAnotacion)} className={inputCls}>
              {TIPOS.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
            </select>
          </div>
          <div>
            <label className={labelCls}>FECHA DEL DECRETO *</label>
            <input type="date" required value={datos.fecha_decreto} onChange={(e) => set('fecha_decreto', e.target.value)} className={inputCls} />
          </div>
          <SacerdoteSelect label="AUTORIZADO POR *" sacerdotes={sacerdotes} value={datos.autorizado_por}
            onChange={(v) => set('autorizado_por', v)} />
        </div>
        <BotonesPadre soloPropio capilla={capilla} sacerdotes={sacerdotes}
          onAgregado={(s) => { agregarSacerdote(s); set('autorizado_por', { id: s.id }); }} />
        <div>
          <label className={labelCls}>DESCRIPCIÓN *</label>
          <textarea required rows={3} value={datos.descripcion} onChange={(e) => set('descripcion', e.target.value.toUpperCase())} className={inputCls} />
        </div>
        <p className="text-[10px] text-slate-400 normal-case">
          Las notas no se editan ni se borran. Para corregir una, emita otra de tipo Rectificación.
        </p>
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
          <button
            type="submit"
            disabled={guardando || !datos.partida_bautismo || !datos.autorizado_por}
            className="px-5 py-2 text-sm font-semibold rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white flex items-center gap-2 cursor-pointer"
          >
            <Save className="w-4 h-4" /> {guardando ? 'Guardando...' : 'Emitir nota'}
          </button>
        </div>
      </form>
    </div>
  );
};
