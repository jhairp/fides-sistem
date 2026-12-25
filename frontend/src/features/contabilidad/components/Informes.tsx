import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Download, Lock, LockOpen } from 'lucide-react';
import type { InformeAnual, InformeMensual, InformePorTipo, Reserva } from '../../../domain/types';
import { contabilidadService } from '../../../services/contabilidad';
import { reservasService } from '../../../services/eventos';
import { FeatureTable } from '../../../components/common/FeatureTable';
import type { TableColumn } from '../../../components/common/FeatureTable';
import { MESES, bs } from '../../eventos/calendario';
import { descargarCsv, num } from '../csv';
import { Cargando } from '../../../components/common/Cargando';

const tarjeta = 'p-4 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800';
const btnCsv = 'px-3 py-1.5 rounded-xl text-[11px] font-black text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 flex items-center gap-1.5 cursor-pointer';
const GRUPO: Record<string, string> = {
  INGRESOS_GENERALES: 'INGRESOS GENERALES', EGRESOS_ADMINISTRATIVOS: 'EGRESOS ADMINISTRATIVOS', EGRESOS_OPERATIVOS: 'EGRESOS OPERATIVOS',
};
const Vacio: React.FC<{ texto: string }> = ({ texto }) => <p className="p-12 text-center text-xs font-bold uppercase text-slate-500">{texto}</p>;
// Carga por clave (deps): mientras la clave no coincide con la última respuesta, se muestra "cargando"
const useCarga = <T,>(cargar: () => Promise<T>, deps: unknown[]) => {
  const clave = JSON.stringify(deps);
  const [r, setR] = useState<{ clave: string; dato: T | null; error: boolean }>({ clave: '', dato: null, error: false });
  useEffect(() => {
    let vivo = true;
    cargar().then((dato) => vivo && setR({ clave, dato, error: false })).catch(() => vivo && setR({ clave, dato: null, error: true }));
    return () => { vivo = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave]);
  return r.clave === clave ? r : { dato: null, error: false };
};

export const Totales: React.FC<{ ingresos: number; egresos: number; saldoAnterior?: number }> = ({ ingresos, egresos, saldoAnterior }) => {
  const caja = (t: string, v: number, color: string) => (
    <div className={tarjeta}>
      <p className="text-[10px] font-black uppercase text-slate-400">{t}</p>
      <p className={`text-lg font-black ${color}`}>{bs(v)}</p>
    </div>
  );
  return (
    <div className={`grid gap-3 ${saldoAnterior === undefined ? 'grid-cols-3' : 'grid-cols-2 md:grid-cols-4'}`}>
      {saldoAnterior !== undefined && caja('SALDO MES ANTERIOR', saldoAnterior, 'text-slate-900 dark:text-slate-100')}
      {caja('TOTAL INGRESOS', ingresos, 'text-emerald-700 dark:text-emerald-300')}
      {caja('TOTAL EGRESOS', egresos, 'text-rose-700 dark:text-rose-300')}
      {caja(saldoAnterior === undefined ? 'DIFERENCIA' : 'SALDO', (saldoAnterior || 0) + ingresos - egresos, 'text-blue-700 dark:text-blue-300')}
    </div>
  );
};

interface MensualProps {
  capilla: string;
  anio: number;
  mes: number;
  version: number;
  puedeCerrar: boolean;
  puedeReabrir: boolean;
  onCierre: (accion: 'cerrar' | 'reabrir') => void;
}

/** Cuentas mensuales con el formato del libro: saldo del mes anterior, cada cuenta por grupo, totales y saldo. */
export const CuentasMensuales: React.FC<MensualProps> = ({ capilla, anio, mes, version, puedeCerrar, puedeReabrir, onCierre }) => {
  const { dato: inf, error } = useCarga<InformeMensual>(() => contabilidadService.mensual(capilla, anio, mes), [capilla, anio, mes, version]);
  if (error) return <Vacio texto="NO SE PUDO CARGAR EL INFORME." />;
  if (!inf) return <Cargando texto="Cargando informe…" />;
  const cerrado = inf.cierre?.estado === 'CERRADO';
  const exportar = () => descargarCsv(`cuentas_${anio}_${String(mes).padStart(2, '0')}`, [
    ['CUENTAS MENSUALES', `${MESES[mes - 1]} ${anio}`],
    ['SALDO MES ANTERIOR', num(inf.saldo_anterior)],
    ...inf.grupos.flatMap((g) => [[GRUPO[g.grupo], ''], ...g.cuentas.map((c) => [`${c.codigo} ${c.nombre}`, num(c.total)]), [`TOTAL ${GRUPO[g.grupo]}`, num(g.total)]]),
    ['TOTAL INGRESOS', num(inf.total_ingresos)], ['TOTAL EGRESOS', num(inf.total_egresos)], ['SALDO', num(inf.saldo)],
  ]);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-end gap-2">
        {capilla ? (
          <span className={`px-2 py-1 rounded-full text-[10px] font-black ${cerrado ? 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300' : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'}`}>
            {cerrado ? `MES CERRADO POR ${inf.cierre?.cerrado_por_username || ''}` : 'MES ABIERTO'}
          </span>
        ) : <span className="text-[10px] font-black text-slate-400">ELIJA UNA CAPILLA PARA CERRAR EL MES</span>}
        {capilla && !cerrado && puedeCerrar && (
          <button onClick={() => onCierre('cerrar')} className="px-3 py-1.5 rounded-xl text-[11px] font-black bg-slate-800 hover:bg-slate-700 text-white flex items-center gap-1.5 cursor-pointer"><Lock className="w-4 h-4" /> Cerrar mes</button>
        )}
        {capilla && cerrado && puedeReabrir && (
          <button onClick={() => onCierre('reabrir')} className="px-3 py-1.5 rounded-xl text-[11px] font-black text-amber-700 dark:text-amber-300 hover:bg-amber-50 dark:hover:bg-slate-800 flex items-center gap-1.5 cursor-pointer"><LockOpen className="w-4 h-4" /> Reabrir mes</button>
        )}
        <button onClick={exportar} className={btnCsv}><Download className="w-4 h-4" /> CSV</button>
      </div>
      <Totales saldoAnterior={Number(inf.saldo_anterior)} ingresos={Number(inf.total_ingresos)} egresos={Number(inf.total_egresos)} />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-3">
        {inf.grupos.map((g) => (
          <div key={g.grupo} className={`${tarjeta} space-y-1 text-[11px] font-bold uppercase`}>
            <p className={`text-xs font-black mb-2 ${g.tipo === 'INGRESO' ? 'text-emerald-700 dark:text-emerald-300' : 'text-rose-700 dark:text-rose-300'}`}>{GRUPO[g.grupo]}</p>
            {g.cuentas.map((c) => (
              <div key={c.codigo} className={`flex justify-between gap-2 ${Number(c.total) ? 'text-slate-800 dark:text-slate-200' : 'text-slate-400'}`}>
                <span className="truncate">{c.codigo} {c.nombre}</span><span className="font-mono shrink-0">{bs(c.total)}</span>
              </div>
            ))}
            <div className="flex justify-between pt-2 mt-2 border-t border-slate-200 dark:border-slate-800 text-slate-900 dark:text-slate-100 font-black">
              <span>TOTAL</span><span className="font-mono">{bs(g.total)}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

/** Barras de ingresos y egresos por mes en SVG (mismo enfoque que el gráfico del dashboard, sin librerías). */
const GraficoMeses: React.FC<{ meses: InformeAnual['meses'] }> = ({ meses }) => {
  const max = Math.max(1, ...meses.flatMap((m) => [Number(m.ingresos), Number(m.egresos)]));
  const W = 640, base = 170, alto = 150, paso = W / 12, ancho = Math.min(16, paso / 3);
  return (
    <div>
      <svg viewBox={`0 0 ${W} 200`} className="w-full h-52" role="img" aria-label="Ingresos y egresos por mes">
        {[0.25, 0.5, 0.75, 1].map((f) => <line key={f} x1={0} x2={W} y1={base - alto * f} y2={base - alto * f} className="stroke-slate-200 dark:stroke-slate-800" strokeDasharray="3 4" />)}
        {meses.map((m, i) => {
          const x = i * paso + paso / 2;
          return (
            <g key={m.mes}>
              {([[Number(m.ingresos), 'fill-emerald-500', 'INGRESOS'], [Number(m.egresos), 'fill-rose-500', 'EGRESOS']] as const).map(([v, cls, nombre], j) => {
                const h = (v / max) * alto;
                return (
                  <motion.rect key={nombre} x={x - ancho - 1 + j * (ancho + 2)} width={ancho} rx={3} className={cls}
                    initial={{ y: base, height: 0 }} animate={{ y: base - h, height: h }} transition={{ duration: 0.6, delay: i * 0.04 }}>
                    <title>{`${MESES[m.mes - 1]} · ${nombre}: ${bs(v)}`}</title>
                  </motion.rect>
                );
              })}
              <text x={x} y={base + 18} textAnchor="middle" className="fill-slate-500 text-[11px] font-bold">{MESES[m.mes - 1].slice(0, 3)}</text>
            </g>
          );
        })}
      </svg>
      <div className="flex justify-center gap-4 text-[10px] font-bold text-slate-500 uppercase">
        <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-sm bg-emerald-500" />Ingresos</span>
        <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-sm bg-rose-500" />Egresos</span>
      </div>
    </div>
  );
};

export const ResumenAnual: React.FC<{ capilla: string; anio: number; version: number }> = ({ capilla, anio, version }) => {
  const { dato, error } = useCarga<InformeAnual>(() => contabilidadService.anual(capilla, anio), [capilla, anio, version]);
  if (error) return <Vacio texto="NO SE PUDO CARGAR EL INFORME." />;
  if (!dato) return <Cargando texto="Cargando informe…" />;
  type Fila = InformeAnual['meses'][number];
  const columnas: TableColumn<Fila>[] = [
    { header: 'MES', render: (m) => MESES[m.mes - 1] },
    { header: 'INGRESOS', className: 'text-right', render: (m) => bs(m.ingresos) },
    { header: 'EGRESOS', className: 'text-right', render: (m) => bs(m.egresos) },
    { header: 'DIFERENCIA', className: 'text-right', render: (m) => bs(Number(m.ingresos) - Number(m.egresos)) },
    { header: 'SALDO ACUMULADO', className: 'text-right', render: (m) => bs(m.saldo) },
  ];
  const suma = (k: 'ingresos' | 'egresos') => dato.meses.reduce((s, m) => s + Number(m[k]), 0);
  return (
    <div className="space-y-3">
      <div className="flex justify-end">
        <button className={btnCsv} onClick={() => descargarCsv(`resumen_${anio}`, [['MES', 'INGRESOS', 'EGRESOS', 'SALDO'],
          ...dato.meses.map((m) => [MESES[m.mes - 1], num(m.ingresos), num(m.egresos), num(m.saldo)])])}><Download className="w-4 h-4" /> CSV</button>
      </div>
      <Totales ingresos={suma('ingresos')} egresos={suma('egresos')} />
      <div className={tarjeta}><GraficoMeses meses={dato.meses} /></div>
      <FeatureTable title={`RESUMEN ${anio}`} data={dato.meses} columns={columnas} loading={false} emptyMessage="" defaultPageSize={12} />
    </div>
  );
};

export const IngresosPorTipo: React.FC<{ capilla: string; desde: string; hasta: string; version: number }> = ({ capilla, desde, hasta, version }) => {
  const { dato, error } = useCarga<InformePorTipo>(() => contabilidadService.porTipo(capilla, desde, hasta), [capilla, desde, hasta, version]);
  if (error) return <Vacio texto="NO SE PUDO CARGAR EL INFORME." />;
  if (!dato) return <Cargando texto="Cargando informe…" />;
  type Fila = InformePorTipo['tipos'][number];
  const columnas: TableColumn<Fila>[] = [
    { header: 'TIPO DE EVENTO', render: (t) => t.tipo },
    { header: 'RESERVAS PAGADAS', className: 'text-right', render: (t) => t.cantidad },
    { header: 'TOTAL', className: 'text-right', render: (t) => bs(t.total) },
  ];
  return (
    <div className="space-y-3">
      <div className="flex justify-end">
        <button className={btnCsv} onClick={() => descargarCsv(`ingresos_por_tipo_${desde}_${hasta}`, [['TIPO', 'RESERVAS', 'TOTAL'],
          ...dato.tipos.map((t) => [t.tipo, t.cantidad, num(t.total)])])}><Download className="w-4 h-4" /> CSV</button>
      </div>
      <FeatureTable title="INGRESOS DE RESERVAS POR TIPO DE EVENTO" data={dato.tipos} columns={columnas} loading={false} emptyMessage="SIN INGRESOS DE RESERVAS EN ESTE PERIODO." />
    </div>
  );
};

/** Reservas con pago parcial: el anticipo aún no es ingreso contable. */
export const Anticipos: React.FC<{ capilla: string; version: number }> = ({ capilla, version }) => {
  const { dato, error } = useCarga<Reserva[]>(() => reservasService.listar({ estado: 'PAGO_PARCIAL', capilla: capilla || undefined }), [capilla, version]);
  if (error) return <Vacio texto="NO SE PUDO CARGAR EL INFORME." />;
  if (!dato) return <Cargando texto="Cargando informe…" />;
  const columnas: TableColumn<Reserva>[] = [
    { header: 'EVENTO', render: (r) => `${new Date(r.evento_inicio).toLocaleDateString('es-BO')} · ${r.tipo_nombre}` },
    { header: 'CAPILLA', render: (r) => r.capilla_nombre },
    { header: 'SOLICITANTE', render: (r) => r.solicitante_nombre },
    { header: 'TOTAL', className: 'text-right', render: (r) => bs(r.monto_total) },
    { header: 'PAGADO', className: 'text-right', render: (r) => bs(r.pagado) },
    { header: 'SALDO', className: 'text-right', render: (r) => <span className="text-rose-600">{bs(r.saldo)}</span> },
  ];
  const total = (k: 'pagado' | 'saldo') => dato.reduce((s, r) => s + Number(r[k]), 0);
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-[11px] font-bold uppercase text-slate-500">ANTICIPOS RECIBIDOS {bs(total('pagado'))} · SALDO POR COBRAR {bs(total('saldo'))}. AÚN NO SON INGRESO: LO SERÁN AL COMPLETAR EL PAGO.</p>
        <button className={btnCsv} onClick={() => descargarCsv('anticipos', [['EVENTO', 'TIPO', 'CAPILLA', 'SOLICITANTE', 'TOTAL', 'PAGADO', 'SALDO'],
          ...dato.map((r) => [r.evento_inicio.slice(0, 10), r.tipo_nombre, r.capilla_nombre, r.solicitante_nombre, num(r.monto_total), num(r.pagado), num(r.saldo)])])}>
          <Download className="w-4 h-4" /> CSV
        </button>
      </div>
      <FeatureTable title="ANTICIPOS (PAGO PARCIAL)" data={dato} columns={columnas} loading={false} emptyMessage="NO HAY RESERVAS CON PAGO PARCIAL." />
    </div>
  );
};
