import React from 'react';
import { Church, Clock, Plus } from 'lucide-react';
import type { HorarioAtencion, HorarioMisa } from '../../../domain/types';
import { FeatureTable } from '../../../components/common/FeatureTable';
import type { TableColumn } from '../../../components/common/FeatureTable';
import { EditButton } from '../../../components/common/TableButtons';
import { DIAS_LARGOS, bs } from '../../eventos/calendario';
import { corto } from '../horarios';

interface Props {
  franjas: HorarioAtencion[];
  misas: HorarioMisa[];
  onNuevo: (clase: 'franja' | 'misa') => void;
  onFranja: (f: HorarioAtencion) => void;
  onMisa: (m: HorarioMisa) => void;
}

const estado = (e: string) => (
  <span className={`px-2 py-0.5 rounded-full text-[10px] font-black ${e === 'ACTIVO' ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300' : 'bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-400'}`}>{e}</span>
);
const btnNuevo = 'px-3 py-1.5 rounded-xl text-[11px] font-black text-blue-700 dark:text-blue-300 hover:bg-blue-50 dark:hover:bg-slate-800 flex items-center gap-1.5 cursor-pointer';

/**
 * Horario permanente: grilla semanal de atención, descansos/almuerzo y misas fijas. Rige todas las semanas;
 * las cancelaciones de un día u horario concreto se registran aparte como bloqueos.
 */
export const PanelPermanente: React.FC<Props> = ({ franjas, misas, onNuevo, onFranja, onMisa }) => {
  const colFranjas: TableColumn<HorarioAtencion>[] = [
    { header: 'DÍA', render: (f) => DIAS_LARGOS[f.dia_semana] },
    { header: 'HORARIO', render: (f) => `${corto(f.hora_inicio)} – ${corto(f.hora_fin)}` },
    { header: 'CLASE', render: (f) => (f.clase === 'ATENCION' ? 'ATENCIÓN' : 'DESCANSO / ALMUERZO') },
    { header: 'ESTADO', render: (f) => estado(f.estado) },
    { header: 'ACCIONES', className: 'text-center', render: (f) => <div className="flex justify-center"><EditButton onClick={() => onFranja(f)} title="Editar o dar de baja" /></div> },
  ];
  const colMisas: TableColumn<HorarioMisa>[] = [
    { header: 'DÍA', render: (m) => DIAS_LARGOS[m.dia_semana] },
    { header: 'HORA', render: (m) => corto(m.hora) },
    { header: 'TIPO', render: (m) => m.tipo_nombre },
    { header: 'PRECIO', render: (m) => bs(m.precio_intencion ?? m.precio_tipo) },
    { header: 'ESTADO', render: (m) => estado(m.estado) },
    { header: 'ACCIONES', className: 'text-center', render: (m) => <div className="flex justify-center"><EditButton onClick={() => onMisa(m)} title="Editar o dar de baja" /></div> },
  ];
  const orden = <T extends { dia_semana: number }>(a: T[], k: (x: T) => string) => [...a].sort((x, y) => x.dia_semana - y.dia_semana || k(x).localeCompare(k(y)));

  return (
    <div className="space-y-4">
      <p className="text-[11px] font-bold uppercase text-slate-500">
        ESTE HORARIO SE REPITE TODAS LAS SEMANAS. PARA CANCELAR UN DÍA U HORARIO CONCRETO USE "CANCELACIONES Y BLOQUEOS" O HAGA CLIC SOBRE ESE DÍA EN EL CALENDARIO.
      </p>
      <div className="flex justify-end gap-1">
        <button onClick={() => onNuevo('franja')} className={btnNuevo}><Clock className="w-4 h-4" /><Plus className="w-3 h-3" /> FRANJA DE ATENCIÓN O DESCANSO</button>
        <button onClick={() => onNuevo('misa')} className={btnNuevo}><Church className="w-4 h-4" /><Plus className="w-3 h-3" /> MISA FIJA</button>
      </div>
      <FeatureTable title="ATENCIÓN Y DESCANSOS" data={orden(franjas, (f) => f.hora_inicio)} columns={colFranjas} loading={false} emptyMessage="SIN HORARIO DE ATENCIÓN CONFIGURADO." />
      <FeatureTable title="MISAS FIJAS" data={orden(misas, (m) => m.hora)} columns={colMisas} loading={false} emptyMessage="SIN MISAS FIJAS." />
    </div>
  );
};
