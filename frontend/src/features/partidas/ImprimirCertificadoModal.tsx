import React, { useState } from 'react';
import { Printer } from 'lucide-react';
import type { Persona } from '../../domain/types';
import { inputCls } from './utils';
import { SelectBuscador } from '../../components/common/SelectBuscador';

interface Props {
  descripcion: string;
  sacerdotes: Persona[];
  generando: boolean;
  onClose: () => void;
  onConfirm: (presbiteroId: string) => void;
}

/** Elige al presbítero que firma ("El Suscrito Presbítero") y genera el PDF. */
export const ImprimirCertificadoModal: React.FC<Props> = ({ descripcion, sacerdotes, generando, onClose, onConfirm }) => {
  const [presbitero, setPresbitero] = useState('');
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <form
        onSubmit={(e) => { e.preventDefault(); onConfirm(presbitero); }}
        className="w-full max-w-md p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl space-y-3 text-xs uppercase font-bold"
      >
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <Printer className="w-4 h-4 text-blue-600" /> IMPRIMIR CERTIFICADO
        </h3>
        <p className="text-slate-500">{descripcion}</p>
        <div>
          <label className="text-[10px] text-slate-400 block mb-1">PRESBÍTERO QUE FIRMA *</label>
          <SelectBuscador required value={presbitero} onChange={setPresbitero} className={inputCls} placeholder="SELECCIONE"
            opciones={sacerdotes.map((s) => ({ value: s.id || '', label: s.nombre_completo || '' }))} />
        </div>
        <p className="text-[10px] text-slate-400 normal-case">Use la hoja membretada; el PDF solo imprime el cuerpo del certificado.</p>
        <div className="pt-2 flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">CANCELAR</button>
          <button type="submit" disabled={generando} className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-black cursor-pointer">
            {generando ? 'GENERANDO...' : 'GENERAR PDF'}
          </button>
        </div>
      </form>
    </div>
  );
};
