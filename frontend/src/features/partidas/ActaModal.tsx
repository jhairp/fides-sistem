import React from 'react';
import { FileText, X } from 'lucide-react';

export type FilaActa = [string, string | undefined | null];

/** Acta de solo lectura: lista de pares etiqueta / valor. */
export const ActaModal: React.FC<{ titulo: string; filas: FilaActa[]; onClose: () => void }> = ({ titulo, filas, onClose }) => {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm" onClick={onClose}>
      <div onClick={(e) => e.stopPropagation()} className="w-full max-w-2xl max-h-[90vh] overflow-y-auto p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-black uppercase text-slate-900 dark:text-slate-100 flex items-center gap-2">
            <FileText className="w-4 h-4 text-blue-600" /> {titulo}
          </h3>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 cursor-pointer"><X className="w-4 h-4" /></button>
        </div>
        <dl className="grid grid-cols-3 gap-x-4 gap-y-2 text-xs uppercase">
          {filas.map(([k, v]) => (
            <React.Fragment key={k}>
              <dt className="font-bold text-slate-400">{k}</dt>
              <dd className="col-span-2 font-semibold text-slate-800 dark:text-slate-200">{v || '—'}</dd>
            </React.Fragment>
          ))}
        </dl>
      </div>
    </div>
  );
};
