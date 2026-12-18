import React from 'react';
import { motion } from 'framer-motion';
import { Ban, Clock, MapPin, Plus, User } from 'lucide-react';
import type { BloqueoCalendario, EventoLiturgico } from '../../domain/types';
import { DIAS, MESES, bloqueosDelDia, estiloPago, estiloTipo, diasDelMes, hora, lunes, mismoDia, porDia, sumarDias, ymd } from './calendario';

interface VistaProps {
  ref_: Date;
  eventos: EventoLiturgico[];
  onEvento: (e: EventoLiturgico) => void;
  onNuevo?: (dia: Date) => void;
  bloqueos?: BloqueoCalendario[];
}

/** Franja gris de un bloqueo (feriado, retiro...) con su motivo */
const Franja: React.FC<{ b: BloqueoCalendario; detalle?: boolean }> = ({ b, detalle }) => {
  const texto = `${b.motivo}${b.descripcion ? ` · ${b.descripcion}` : ''}${b.capilla_nombre ? ` · ${b.capilla_nombre}` : ' · TODA LA PARROQUIA'}`;
  return (
    <div title={texto} onClick={(ev) => ev.stopPropagation()}
      className="w-full flex items-center gap-1 px-1.5 py-0.5 rounded-md bg-slate-300/70 dark:bg-slate-700/80 text-slate-700 dark:text-slate-200 text-[10px] font-black truncate cursor-default">
      <Ban className="w-3 h-3 shrink-0" />
      <span className="truncate">{detalle ? texto : `${b.motivo}${b.descripcion ? ` · ${b.descripcion}` : ''}`}</span>
    </div>
  );
};

const Chip: React.FC<{ e: EventoLiturgico; onClick: () => void; detalle?: boolean }> = ({ e, onClick, detalle }) => (
  <button
    type="button"
    onClick={(ev) => { ev.stopPropagation(); onClick(); }}
    title={`${hora(e.fecha_hora_inicio)} ${e.titulo} · ${e.capilla_nombre}${e.estado_pago === 'PAGO_PARCIAL' ? ` · PAGO PARCIAL${e.saldo ? `, SALDO Bs ${e.saldo}` : ''}` : ''}`}
    className={`w-full text-left px-1.5 py-0.5 rounded-md border text-[10px] font-bold truncate cursor-pointer hover:brightness-95 transition-all ${estiloTipo(e.tipo_codigo).chip} ${estiloPago(e)} ${e.estado === 'CANCELADO' ? 'line-through opacity-50' : ''}`}
  >
    <span className="font-mono">{hora(e.fecha_hora_inicio)}</span> {e.titulo}
    {detalle && (
      <span className="block font-semibold opacity-80 truncate">{e.capilla_nombre}{e.sacerdote_nombre ? ` · ${e.sacerdote_nombre}` : ''}</span>
    )}
  </button>
);

export const VistaMes: React.FC<VistaProps> = ({ ref_, eventos, onEvento, onNuevo, bloqueos = [] }) => {
  const mapa = porDia(eventos);
  const hoy = new Date();
  return (
    <div className="rounded-2xl overflow-hidden border border-blue-100 dark:border-slate-800 bg-white dark:bg-slate-900">
      <div className="grid grid-cols-7 bg-blue-50 dark:bg-slate-800/70">
        {DIAS.map((d) => <div key={d} className="py-2 text-center text-[10px] font-black text-slate-500 dark:text-slate-400 tracking-wider">{d}</div>)}
      </div>
      <div className="grid grid-cols-7">
        {diasDelMes(ref_).map((dia, i) => {
          const lista = mapa.get(ymd(dia)) || [];
          const fuera = dia.getMonth() !== ref_.getMonth();
          const esHoy = mismoDia(dia, hoy);
          return (
            <motion.div
              key={ymd(dia)}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.008 }}
              onClick={() => onNuevo?.(dia)}
              className={`group min-h-28 p-1.5 border-t border-l border-blue-50 dark:border-slate-800 space-y-1 ${fuera ? 'bg-slate-50/70 dark:bg-slate-950/40' : ''} ${onNuevo ? 'cursor-pointer hover:bg-blue-50/60 dark:hover:bg-slate-800/40' : ''}`}
            >
              <div className="flex items-center justify-between">
                <span className={`w-6 h-6 flex items-center justify-center rounded-full text-[11px] font-black ${esHoy ? 'bg-blue-600 text-white' : fuera ? 'text-slate-300 dark:text-slate-600' : 'text-slate-700 dark:text-slate-300'}`}>
                  {dia.getDate()}
                </span>
                {onNuevo && <Plus className="w-3.5 h-3.5 text-blue-500 opacity-0 group-hover:opacity-100 transition-opacity" />}
              </div>
              {bloqueosDelDia(bloqueos, dia).map((b) => <Franja key={b.id} b={b} />)}
              {lista.slice(0, 3).map((e) => <Chip key={e.id} e={e} onClick={() => onEvento(e)} />)}
              {lista.length > 3 && <p className="text-[10px] font-bold text-blue-600 dark:text-blue-400 px-1">+{lista.length - 3} MÁS</p>}
            </motion.div>
          );
        })}
      </div>
    </div>
  );
};

export const VistaSemana: React.FC<VistaProps> = ({ ref_, eventos, onEvento, onNuevo, bloqueos = [] }) => {
  const mapa = porDia(eventos);
  const inicio = lunes(ref_);
  const hoy = new Date();
  return (
    <div className="grid grid-cols-1 md:grid-cols-7 gap-2">
      {Array.from({ length: 7 }, (_, i) => sumarDias(inicio, i)).map((dia, i) => {
        const lista = mapa.get(ymd(dia)) || [];
        return (
          <motion.div
            key={ymd(dia)}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.04 }}
            className={`rounded-2xl border p-2 space-y-1.5 min-h-64 bg-white dark:bg-slate-900 ${mismoDia(dia, hoy) ? 'border-blue-500 ring-2 ring-blue-500/20' : 'border-blue-100 dark:border-slate-800'}`}
          >
            <div className="flex items-center justify-between pb-1 border-b border-slate-100 dark:border-slate-800">
              <p className="text-[10px] font-black text-slate-500">{DIAS[i]} <span className="text-slate-900 dark:text-slate-100 text-sm">{dia.getDate()}</span></p>
              {onNuevo && (
                <button type="button" onClick={() => onNuevo(dia)} className="p-1 rounded-lg text-blue-600 hover:bg-blue-50 dark:hover:bg-slate-800 cursor-pointer" title="Nuevo evento">
                  <Plus className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
            {bloqueosDelDia(bloqueos, dia).map((b) => <Franja key={b.id} b={b} detalle />)}
            {lista.length === 0 && <p className="text-[10px] text-slate-400 text-center pt-4">SIN EVENTOS</p>}
            {lista.map((e) => <Chip key={e.id} e={e} onClick={() => onEvento(e)} detalle />)}
          </motion.div>
        );
      })}
    </div>
  );
};

export const VistaAgenda: React.FC<VistaProps> = ({ ref_, eventos, onEvento, bloqueos = [] }) => {
  // Días del mes con eventos o con bloqueos
  const mapa = porDia(eventos);
  const finMes = new Date(ref_.getFullYear(), ref_.getMonth() + 1, 0).getDate();
  for (let n = 1; n <= finMes; n++) {
    const d = new Date(ref_.getFullYear(), ref_.getMonth(), n);
    if (bloqueosDelDia(bloqueos, d).length && !mapa.has(ymd(d))) mapa.set(ymd(d), []);
  }
  const dias = [...mapa.entries()].sort((a, b) => a[0].localeCompare(b[0]));
  if (!dias.length) return <p className="p-10 text-center text-xs font-bold text-slate-400 uppercase rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">No hay eventos en este periodo.</p>;
  return (
    <div className="space-y-3">
      {dias.map(([k, lista], i) => {
        const d = new Date(`${k}T00:00:00`);
        return (
          <motion.div key={k} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.03 }}
            className="flex gap-3 p-3 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
            <div className="w-16 flex-shrink-0 text-center">
              <p className="text-[10px] font-black text-slate-400">{DIAS[(d.getDay() + 6) % 7]}</p>
              <p className="text-2xl font-black text-blue-700 dark:text-blue-400 leading-none">{d.getDate()}</p>
              <p className="text-[10px] font-bold text-slate-500">{MESES[d.getMonth()].slice(0, 3)}</p>
            </div>
            <div className="flex-1 space-y-1.5">
              {bloqueosDelDia(bloqueos, d).map((b) => <Franja key={b.id} b={b} detalle />)}
              {lista.map((e) => (
                <button key={e.id} type="button" onClick={() => onEvento(e)}
                  className={`w-full text-left flex flex-wrap items-center gap-x-4 gap-y-1 p-2 rounded-xl border cursor-pointer hover:shadow-md transition-all ${estiloTipo(e.tipo_codigo).chip} ${estiloPago(e)} ${e.estado === 'CANCELADO' ? 'opacity-50 line-through' : ''}`}>
                  <span className="flex items-center gap-1 text-xs font-black font-mono"><Clock className="w-3.5 h-3.5" />{hora(e.fecha_hora_inicio)}–{hora(e.fecha_hora_fin)}</span>
                  <span className="text-xs font-black">{e.titulo}</span>
                  <span className="flex items-center gap-1 text-[10px] font-bold"><MapPin className="w-3 h-3" />{e.capilla_nombre}</span>
                  {e.sacerdote_nombre && <span className="flex items-center gap-1 text-[10px] font-bold"><User className="w-3 h-3" />{e.sacerdote_nombre}</span>}
                  {e.estado_pago === 'PAGO_PARCIAL' && <span className="text-[10px] font-bold">PAGO PARCIAL{e.saldo ? ` · SALDO Bs ${e.saldo}` : ''}</span>}
                  <span className="ml-auto text-[9px] font-black px-1.5 py-0.5 rounded-full bg-white/60 dark:bg-slate-900/60">{e.estado}</span>
                </button>
              ))}
            </div>
          </motion.div>
        );
      })}
    </div>
  );
};
