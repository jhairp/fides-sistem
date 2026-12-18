import React, { useCallback, useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import type { ClaseHorario, HorarioAtencion } from '../../../domain/types';
import type { ActionOverlayType } from '../../../components/common/ActionOverlay';
import { horariosService } from '../../../services/eventos';
import { mensajeErrorApi } from '../../../services/bautismos';
import { StatusToggleButton } from '../../../components/common/TableButtons';
import { DIAS_LARGOS } from '../../eventos/calendario';
import { inputCls, labelCls } from '../../partidas/utils';

interface Props {
  capilla: string;
  triggerAlert: (t: ActionOverlayType, m: string, ms?: number) => void;
}

const corto = (h: string) => h.slice(0, 5);

/** Franjas de atención y de descanso por día de la semana (una tarjeta por día). */
export const PanelAtencion: React.FC<Props> = ({ capilla, triggerAlert }) => {
  const [filas, setFilas] = useState<HorarioAtencion[]>([]);
  const [form, setForm] = useState({ dia_semana: '0', hora_inicio: '08:00', hora_fin: '12:00', clase: 'ATENCION' as ClaseHorario });
  const [error, setError] = useState('');

  const cargar = useCallback(() => horariosService.atencion(capilla).then(setFilas).catch(() => setFilas([])), [capilla]);
  useEffect(() => { cargar(); }, [cargar]);

  const agregar = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await horariosService.crearAtencion({ ...form, capilla, dia_semana: Number(form.dia_semana) });
      triggerAlert('creado', 'FRANJA REGISTRADA');
      cargar();
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO GUARDAR LA FRANJA'));
    }
  };

  const alternar = async (h: HorarioAtencion) => {
    try {
      await horariosService.cambiarEstadoAtencion(h);
      triggerAlert(h.estado === 'ACTIVO' ? 'eliminado' : 'activo', h.estado === 'ACTIVO' ? 'FRANJA DESACTIVADA' : 'FRANJA ACTIVADA');
      cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CAMBIAR EL ESTADO'), 3000);
    }
  };

  return (
    <div className="space-y-3">
      <form onSubmit={agregar} className="grid grid-cols-2 md:grid-cols-5 gap-2 items-end p-3 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        <div>
          <label className={labelCls}>DÍA</label>
          <select className={inputCls} value={form.dia_semana} onChange={(e) => setForm({ ...form, dia_semana: e.target.value })}>
            {DIAS_LARGOS.map((d, i) => <option key={d} value={i}>{d}</option>)}
          </select>
        </div>
        <div>
          <label className={labelCls}>DESDE</label>
          <input type="time" required className={inputCls} value={form.hora_inicio} onChange={(e) => setForm({ ...form, hora_inicio: e.target.value })} />
        </div>
        <div>
          <label className={labelCls}>HASTA</label>
          <input type="time" required className={inputCls} value={form.hora_fin} onChange={(e) => setForm({ ...form, hora_fin: e.target.value })} />
        </div>
        <div>
          <label className={labelCls}>CLASE</label>
          <select className={inputCls} value={form.clase} onChange={(e) => setForm({ ...form, clase: e.target.value as ClaseHorario })}>
            <option value="ATENCION">ATENCIÓN</option>
            <option value="DESCANSO">DESCANSO / ALMUERZO</option>
          </select>
        </div>
        <button type="submit" className="flex items-center justify-center gap-1 px-5 py-2.5 text-sm font-bold rounded-xl bg-amber-500 hover:bg-amber-600 text-slate-950 shadow-md cursor-pointer">
          <Plus className="w-4 h-4" /> AGREGAR
        </button>
        {error && <p className="col-span-full text-xs font-bold text-rose-600">{error}</p>}
      </form>

      <p className="text-[11px] text-slate-500 px-1">Sin franjas de atención la capilla no limita los horarios de los eventos.</p>
      <div className="grid grid-cols-1 md:grid-cols-4 xl:grid-cols-7 gap-2">
        {DIAS_LARGOS.map((d, i) => {
          const delDia = filas.filter((f) => f.dia_semana === i);
          return (
            <div key={d} className="rounded-2xl border border-blue-100 dark:border-slate-800 bg-white dark:bg-slate-900 p-2 space-y-1.5 min-h-32">
              <p className="text-[10px] font-black text-slate-500 pb-1 border-b border-slate-100 dark:border-slate-800">{d}</p>
              {delDia.length === 0 && <p className="text-[10px] text-slate-400 text-center pt-3">SIN HORARIO</p>}
              {delDia.map((f) => (
                <div key={f.id} className={`flex items-center justify-between gap-1 px-2 py-1 rounded-lg text-[11px] font-bold ${f.clase === 'ATENCION' ? 'bg-emerald-50 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300' : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'} ${f.estado === 'INACTIVO' ? 'opacity-50' : ''}`}>
                  <span className="font-mono">{corto(f.hora_inicio)}–{corto(f.hora_fin)}{f.clase === 'DESCANSO' ? ' ☕' : ''}</span>
                  <StatusToggleButton isActive={f.estado === 'ACTIVO'} onToggle={() => alternar(f)} activeText="ACTIVO" inactiveText="INACTIVO" />
                </div>
              ))}
            </div>
          );
        })}
      </div>
    </div>
  );
};
