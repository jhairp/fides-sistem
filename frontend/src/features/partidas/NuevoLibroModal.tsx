import React, { useEffect, useState } from 'react';
import { BookPlus } from 'lucide-react';
import type { Capilla } from '../../domain/types';
import { apiService } from '../../services/api';
import { inputCls } from './utils';
import { SelectBuscador } from '../../components/common/SelectBuscador';

interface Props {
  titulo: string;
  guardando: boolean;
  onClose: () => void;
  onSubmit: (data: { capilla: string; numero_libro: string; fecha_apertura: string }) => void;
}

/** Crea un libro sacramental. El backend solo acepta capillas de la jurisdicción del usuario. */
export const NuevoLibroModal: React.FC<Props> = ({ titulo, guardando, onClose, onSubmit }) => {
  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [datos, setDatos] = useState({ capilla: '', numero_libro: '', fecha_apertura: new Date().toISOString().split('T')[0] });

  useEffect(() => {
    apiService.getCapillas()
      .then((cs) => {
        setCapillas(cs);
        if (cs.length === 1) setDatos((d) => ({ ...d, capilla: cs[0].id }));
      })
      .catch(() => setCapillas([]));
  }, []);

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <form
        onSubmit={(e) => { e.preventDefault(); onSubmit(datos); }}
        className="w-full max-w-md p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl space-y-3 text-xs uppercase font-bold"
      >
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <BookPlus className="w-4 h-4 text-blue-600" /> {titulo}
        </h3>
        <div>
          <label className="text-[10px] text-slate-400 block mb-1">CAPILLA *</label>
          <SelectBuscador required value={datos.capilla} onChange={(v) => setDatos({ ...datos, capilla: v })} className={inputCls} placeholder="SELECCIONE" opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="text-[10px] text-slate-400 block mb-1">NÚMERO DE LIBRO *</label>
            <input required value={datos.numero_libro} onChange={(e) => setDatos({ ...datos, numero_libro: e.target.value.toUpperCase() })} className={inputCls} />
          </div>
          <div>
            <label className="text-[10px] text-slate-400 block mb-1">FECHA DE APERTURA *</label>
            <input type="date" required value={datos.fecha_apertura} onChange={(e) => setDatos({ ...datos, fecha_apertura: e.target.value })} className={inputCls} />
          </div>
        </div>
        <div className="pt-2 flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
          <button type="submit" disabled={guardando} className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white font-semibold cursor-pointer">
            {guardando ? 'Creando...' : 'Crear libro'}
          </button>
        </div>
      </form>
    </div>
  );
};
