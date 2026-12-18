import React from 'react';
import { Inbox, X } from 'lucide-react';
import type { Reserva } from '../../../domain/types';
import { FilaReserva } from './ReservasPanel';

interface Props {
  solicitudes: Reserva[];
  puedeAnular: boolean;
  onCerrar: () => void;
  onCambio: (mensaje: string) => void;
}

/** Bandeja de solicitudes sin pago: no aparecen en el calendario ni apartan el horario hasta registrar un pago. */
export const SolicitudesPanel: React.FC<Props> = ({ solicitudes, puedeAnular, onCerrar, onCambio }) => (
  <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-amber-200 dark:border-amber-900 space-y-3 text-xs uppercase font-bold">
    <div className="flex items-center justify-between">
      <h3 className="flex items-center gap-2 text-sm font-black text-slate-900 dark:text-slate-100">
        <Inbox className="w-4 h-4 text-amber-600" /> SOLICITUDES PENDIENTES DE PAGO ({solicitudes.length})
      </h3>
      <button type="button" onClick={onCerrar} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer" title="Cerrar"><X className="w-5 h-5" /></button>
    </div>
    <p className="text-slate-500">NO APARTAN EL HORARIO: SI OTRA RESERVA EXCLUSIVA SE PAGA ANTES, ESTA DEBE REPROGRAMARSE.</p>
    {solicitudes.length === 0 && <p className="p-6 text-center text-slate-400">NO HAY SOLICITUDES PENDIENTES.</p>}
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-2">
      {solicitudes.map((r) => <FilaReserva key={r.id} r={r} puedeEditar puedeAnular={puedeAnular} mostrarEvento onCambio={onCambio} />)}
    </div>
  </div>
);
