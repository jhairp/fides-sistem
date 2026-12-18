import React, { useState } from 'react';
import { AlertTriangle, ArrowDownCircle, ArrowUpCircle, Save, X } from 'lucide-react';
import type { Capilla, CuentaContable, MovimientoPayload, TipoCuenta } from '../../../domain/types';
import { SelectBuscador } from '../../../components/common/SelectBuscador';
import { Fondo } from '../../eventos/EventoModales';
import { CAJA_MODAL, ymd } from '../../eventos/calendario';
import { inputCls, labelCls } from '../../partidas/utils';

interface Props {
  capillas: Capilla[];
  capilla: string;
  cuentas: CuentaContable[];
  guardando: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (m: MovimientoPayload) => void;
}

/** Ingreso o egreso manual. La cuenta se elige con buscador, separada por tipo; el tipo del movimiento sale de la cuenta. */
export const MovimientoModal: React.FC<Props> = ({ capillas, capilla, cuentas, guardando, error, onClose, onSubmit }) => {
  const [tipo, setTipo] = useState<TipoCuenta>('INGRESO');
  const [d, setD] = useState<MovimientoPayload>({
    capilla: capilla || (capillas.length === 1 ? capillas[0].id : ''), cuenta: '', fecha: ymd(new Date()),
    monto: '', detalle: '', glosa: '', nro_comprobante: '',
  });
  const set = (k: keyof MovimientoPayload, v: string) => setD((x) => ({ ...x, [k]: v }));
  const delTipo = cuentas.filter((c) => c.tipo === tipo && c.estado === 'ACTIVA');
  const errores = [
    ...(Number(d.monto) > 0 ? [] : ['EL MONTO DEBE SER MAYOR A CERO.']),
    ...(d.fecha > ymd(new Date()) ? ['LA FECHA NO PUEDE SER FUTURA.'] : []),
  ];

  return (
    <Fondo>
      <form onSubmit={(e) => { e.preventDefault(); if (!errores.length) onSubmit(d); }} className={CAJA_MODAL}>
        <div className="flex items-start justify-between gap-3">
          <h3 className="text-base text-slate-900 dark:text-slate-100">REGISTRAR MOVIMIENTO</h3>
          <button type="button" onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer" title="Cerrar"><X className="w-5 h-5" /></button>
        </div>

        <div className="flex rounded-xl bg-slate-100 dark:bg-slate-800 p-0.5">
          {([['INGRESO', 'INGRESO', ArrowDownCircle, 'text-emerald-700 dark:text-emerald-300'], ['EGRESO', 'EGRESO', ArrowUpCircle, 'text-rose-700 dark:text-rose-300']] as const).map(([t, texto, Icono, color]) => (
            <button key={t} type="button" onClick={() => { setTipo(t); set('cuenta', ''); }}
              className={`flex-1 flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-[10px] font-black cursor-pointer transition-all ${tipo === t ? `bg-white dark:bg-slate-900 shadow ${color}` : 'text-slate-500'}`}>
              <Icono className="w-3.5 h-3.5" /> {texto}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className={labelCls}>CAPILLA *</label>
            <SelectBuscador required value={d.capilla} onChange={(v) => set('capilla', v)} className={inputCls} placeholder="SELECCIONE"
              opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
          </div>
          <div>
            <label className={labelCls}>FECHA *</label>
            <input type="date" required max={ymd(new Date())} className={inputCls} value={d.fecha} onChange={(e) => set('fecha', e.target.value)} />
          </div>
          <div className="col-span-2">
            <label className={labelCls}>CUENTA DE {tipo} *</label>
            <SelectBuscador required value={d.cuenta} onChange={(v) => set('cuenta', v)} className={inputCls} placeholder="SELECCIONE LA CUENTA"
              opciones={delTipo.map((c) => ({ value: c.id, label: `${c.codigo} ${c.nombre}` }))} />
          </div>
          <div>
            <label className={labelCls}>MONTO (BS) *</label>
            <input type="number" required min="0.01" step="0.01" className={inputCls} value={d.monto} onChange={(e) => set('monto', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>N° COMPROBANTE</label>
            <input maxLength={100} className={inputCls} value={d.nro_comprobante} onChange={(e) => set('nro_comprobante', e.target.value.toUpperCase())} />
          </div>
          <div className="col-span-2">
            <label className={labelCls}>DETALLE *</label>
            <input required maxLength={200} className={inputCls} value={d.detalle} onChange={(e) => set('detalle', e.target.value.toUpperCase())} />
          </div>
          <div className="col-span-2">
            <label className={labelCls}>GLOSA</label>
            <input maxLength={300} className={inputCls} value={d.glosa} onChange={(e) => set('glosa', e.target.value.toUpperCase())} />
          </div>
        </div>

        {(errores.length > 0 && d.monto !== '') || error ? (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 space-y-1">
            {d.monto !== '' && errores.map((m) => <p key={m} className="flex items-center gap-1.5"><AlertTriangle className="w-4 h-4 shrink-0" /> {m}</p>)}
            {error && <p>{error}</p>}
          </div>
        ) : null}

        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">CANCELAR</button>
          <button type="submit" disabled={guardando || errores.length > 0}
            className="px-5 py-2 text-sm font-bold rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white shadow-md flex items-center gap-2 cursor-pointer">
            <Save className="w-4 h-4" /> {guardando ? 'GUARDANDO...' : 'GUARDAR'}
          </button>
        </div>
      </form>
    </Fondo>
  );
};
