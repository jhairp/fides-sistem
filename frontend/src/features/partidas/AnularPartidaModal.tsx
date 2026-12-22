import React, { useState } from 'react';
import { Ban, RotateCcw } from 'lucide-react';

interface Props {
  descripcion: string;
  reactivar?: boolean; // true = pasar de ANULADA a ACTIVA
  guardando: boolean;
  onClose: () => void;
  onConfirm: (motivo: string) => void;
}

/** Cambio de estado de una partida (ACTIVA ⇄ ANULADA): siempre con motivo y registro en auditoría. */
export const AnularPartidaModal: React.FC<Props> = ({ descripcion, reactivar, guardando, onClose, onConfirm }) => {
  const [motivo, setMotivo] = useState('');
  const Icono = reactivar ? RotateCcw : Ban;
  const color = reactivar ? 'emerald' : 'rose';
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          onConfirm(motivo);
        }}
        className="w-full max-w-md p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl space-y-3 text-xs uppercase font-bold"
      >
        <h3 className={`flex items-center gap-2 tracking-wider ${reactivar ? 'text-emerald-700 dark:text-emerald-300' : 'text-rose-700 dark:text-rose-300'}`}>
          <Icono className="w-4 h-4" /> CAMBIAR ESTADO A {reactivar ? 'ACTIVA' : 'ANULADA'}
        </h3>
        <p className="text-slate-500 normal-case font-semibold">
          {descripcion}. La partida no se borra; el cambio de estado se registra en auditoría.
        </p>
        <label className="text-[10px] text-slate-400 block">MOTIVO *</label>
        <textarea
          required
          rows={3}
          value={motivo}
          onChange={(e) => setMotivo(e.target.value.toUpperCase())}
          className="w-full p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-slate-100 uppercase"
        />
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300 cursor-pointer">
            Cancelar
          </button>
          <button type="submit" disabled={guardando || !motivo.trim()}
            className={`px-5 py-2 rounded-xl disabled:opacity-50 text-white font-black cursor-pointer ${color === 'emerald' ? 'bg-emerald-600 hover:bg-emerald-500' : 'bg-rose-600 hover:bg-rose-500'}`}>
            {guardando ? 'Guardando...' : 'Confirmar'}
          </button>
        </div>
      </form>
    </div>
  );
};
