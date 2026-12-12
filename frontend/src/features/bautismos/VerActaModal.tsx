import React from 'react';
import { FileText, X } from 'lucide-react';
import type { PartidaBautismo } from '../../domain/types';
import { fechaDMY, nombreDe } from './utils';

/** Acta de bautismo de solo lectura. */
export const VerActaModal: React.FC<{ bautismo: PartidaBautismo; onClose: () => void }> = ({ bautismo, onClose }) => {
  const p = bautismo.partida_detalle;
  const b = bautismo.bautizado_detalle;
  const filas: [string, string | undefined | null][] = [
    ['Capilla', p?.capilla_nombre],
    ['Libro / Folio / Partida', p ? `${p.libro_numero} / ${p.numero_folio} / ${p.numero_partida}` : ''],
    ['Estado', p?.estado_partida],
    ['Bautizado', nombreDe(b)],
    ['CI / Sexo', [b?.ci, b?.sexo].filter(Boolean).join(' / ')],
    ['Fecha de bautismo', fechaDMY(p?.fecha_sacramento)],
    ['Fecha de nacimiento', fechaDMY(b?.fecha_nacimiento)],
    ['Lugar de nacimiento', b?.lugar_nacimiento],
    ['Padre', nombreDe(bautismo.padre_detalle)],
    ['Madre', nombreDe(bautismo.madre_detalle)],
    ['Padrino', nombreDe(bautismo.padrino_detalle)],
    ['Madrina', nombreDe(bautismo.madrina_detalle)],
    ['Registro civil (oficialía / libro / partida)',
      [b?.reg_civil_oficialia, b?.reg_civil_libro, b?.reg_civil_partida].filter(Boolean).join(' / ')],
    ['Sacerdote celebrante', p?.sacerdote_nombre],
    ['Sacerdote que certifica', p?.sacerdote_certificador_nombre],
    ['Hijo legítimo', bautismo.hijo_legitimo ? 'SÍ' : 'NO'],
    ['Notas marginales', p?.observaciones || 'NINGUNO.'],
  ];
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm" onClick={onClose}>
      <div onClick={(e) => e.stopPropagation()} className="w-full max-w-2xl max-h-[90vh] overflow-y-auto p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-black uppercase text-slate-900 dark:text-slate-100 flex items-center gap-2">
            <FileText className="w-4 h-4 text-blue-600" /> ACTA DE BAUTISMO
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
