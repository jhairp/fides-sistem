import React, { useState } from 'react';
import { XCircle } from 'lucide-react';
import type { MovimientoContable } from '../../../domain/types';
import { FeatureTable } from '../../../components/common/FeatureTable';
import type { TableColumn } from '../../../components/common/FeatureTable';
import { Fondo } from '../../eventos/EventoModales';
import { CAJA_MODAL, bs } from '../../eventos/calendario';
import { inputCls, labelCls } from '../../partidas/utils';
import { Totales } from './Informes';

interface Props {
  movimientos: MovimientoContable[];
  loading: boolean;
  variasCapillas: boolean;
  puedeAnular: boolean;
  onAnular: (m: MovimientoContable, motivo: string) => Promise<boolean>;
}

/** Libro diario: movimientos por fecha con totales de lo válido; anular con motivo (gobierno). */
export const LibroDiario: React.FC<Props> = ({ movimientos, loading, variasCapillas, puedeAnular, onAnular }) => {
  const [anulando, setAnulando] = useState<MovimientoContable | null>(null);
  const [motivo, setMotivo] = useState('');
  const validos = movimientos.filter((m) => m.estado === 'VALIDO');
  const total = (t: string) => validos.filter((m) => m.tipo === t).reduce((s, m) => s + Number(m.monto), 0);
  const ingresos = total('INGRESO');
  const egresos = total('EGRESO');

  const columnas: TableColumn<MovimientoContable>[] = [
    { header: 'FECHA', render: (m) => m.fecha },
    ...(variasCapillas ? [{ header: 'CAPILLA', render: (m: MovimientoContable) => m.capilla_nombre }] : []),
    { header: 'CUENTA', render: (m) => `${m.cuenta_codigo} ${m.cuenta_nombre}` },
    { header: 'DETALLE', render: (m) => <span className={m.estado === 'ANULADO' ? 'line-through' : ''} title={m.glosa}>{m.detalle}</span> },
    { header: 'COMPROBANTE', render: (m) => m.nro_comprobante || '—' },
    { header: 'INGRESO', className: 'text-right', render: (m) => (m.tipo === 'INGRESO' ? <span className="text-emerald-700 dark:text-emerald-300">{bs(m.monto)}</span> : '') },
    { header: 'EGRESO', className: 'text-right', render: (m) => (m.tipo === 'EGRESO' ? <span className="text-rose-700 dark:text-rose-300">{bs(m.monto)}</span> : '') },
    { header: 'ORIGEN', render: (m) => m.origen },
    {
      header: 'ESTADO', render: (m) => (m.estado === 'VALIDO' ? 'VÁLIDO'
        : <span className="text-rose-600" title={`${m.motivo_anulacion} · ${m.anulado_por_username || ''}`}>ANULADO</span>),
    },
    {
      header: 'ACCIONES', className: 'text-center', render: (m) => (puedeAnular && m.estado === 'VALIDO' && m.origen !== 'RESERVA' ? (
        <div className="flex justify-center">
          <button onClick={() => { setAnulando(m); setMotivo(''); }} title="Anular movimiento"
            className="p-2 rounded-lg text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30 cursor-pointer"><XCircle className="w-4 h-4" /></button>
        </div>
      ) : null),
    },
  ];

  return (
    <div className="space-y-3">
      <Totales ingresos={ingresos} egresos={egresos} />
      <FeatureTable title="LIBRO DIARIO" data={movimientos} columns={columnas} loading={loading} emptyMessage="NO HAY MOVIMIENTOS EN ESTE PERIODO." />
      <p className="text-[10px] font-bold uppercase text-slate-400">LOS INGRESOS DE RESERVAS SE ANULAN ANULANDO EL PAGO DESDE EL EVENTO.</p>
      {anulando && (
        <Fondo>
          <form className={CAJA_MODAL} onSubmit={async (e) => { e.preventDefault(); if (await onAnular(anulando, motivo)) setAnulando(null); }}>
            <h3 className="text-base text-slate-900 dark:text-slate-100">ANULAR MOVIMIENTO</h3>
            <p className="text-slate-500">{anulando.fecha} · {anulando.detalle} · {bs(anulando.monto)}</p>
            <div>
              <label className={labelCls}>MOTIVO *</label>
              <input autoFocus required className={inputCls} value={motivo} onChange={(e) => setMotivo(e.target.value.toUpperCase())} />
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setAnulando(null)} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">CANCELAR</button>
              <button type="submit" disabled={!motivo.trim()} className="px-5 py-2 text-sm font-bold rounded-xl bg-rose-600 hover:bg-rose-500 disabled:opacity-50 text-white shadow-md cursor-pointer">ANULAR</button>
            </div>
          </form>
        </Fondo>
      )}
    </div>
  );
};
