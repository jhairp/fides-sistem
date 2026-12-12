import React, { useState } from 'react';
import { Ban, CalendarPlus, CheckCircle2, Clock, Edit3, MapPin, Save, User, X } from 'lucide-react';
import type { Capilla, EventoLiturgico, EventoPayload, Persona, TipoEvento } from '../../domain/types';
import { inputCls, labelCls } from '../partidas/utils';
import { TIPOS_EVENTO, hora, ymd } from './calendario';

const Fondo: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">{children}</div>
);
const caja = 'relative w-full max-w-2xl max-h-[92vh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 space-y-4 text-xs uppercase font-bold';

interface FormProps {
  evento: EventoLiturgico | null; // null = nuevo
  dia: Date;
  capillas: Capilla[];
  sacerdotes: Persona[];
  guardando: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (p: EventoPayload) => void;
}

export const EventoFormModal: React.FC<FormProps> = ({ evento, dia, capillas, sacerdotes, guardando, error, onClose, onSubmit }) => {
  const [d, setD] = useState({
    capilla: evento?.capilla || capillas[0]?.id || '',
    tipo: (evento?.tipo || 'MISA') as TipoEvento,
    titulo: evento?.titulo || 'MISA',
    intencion: evento?.intencion || '',
    solicitante: evento?.solicitante || '',
    fecha: evento ? ymd(new Date(evento.fecha_hora_inicio)) : ymd(dia),
    hora: evento ? hora(evento.fecha_hora_inicio) : '08:00',
    duracion_minutos: evento?.duracion_minutos || 60,
    sacerdote: evento?.sacerdote || '',
    observaciones: evento?.observaciones || '',
  });
  const set = (k: keyof typeof d, v: string | number) => setD((x) => ({ ...x, [k]: v }));
  const cambiarTipo = (t: TipoEvento) =>
    setD((x) => ({ ...x, tipo: t, titulo: !x.titulo || Object.values(TIPOS_EVENTO).some((v) => v.label === x.titulo) || x.titulo === 'MISA' ? TIPOS_EVENTO[t].label : x.titulo }));

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({
      capilla: d.capilla, tipo: d.tipo, titulo: d.titulo, intencion: d.intencion, solicitante: d.solicitante,
      fecha_hora_inicio: new Date(`${d.fecha}T${d.hora}:00`).toISOString(),
      duracion_minutos: Number(d.duracion_minutos), sacerdote: d.sacerdote || null, observaciones: d.observaciones,
    });
  };

  return (
    <Fondo>
      <form onSubmit={enviar} className={caja}>
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <CalendarPlus className="w-4 h-4 text-blue-600" /> {evento ? 'EDITAR EVENTO' : 'NUEVO EVENTO'}
        </h3>
        {error && <p className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 normal-case">{error}</p>}
        <div className="flex flex-wrap gap-1.5">
          {(Object.keys(TIPOS_EVENTO) as TipoEvento[]).map((t) => (
            <button key={t} type="button" onClick={() => cambiarTipo(t)}
              className={`px-2 py-1 rounded-lg border text-[10px] font-black cursor-pointer transition-all ${TIPOS_EVENTO[t].chip} ${d.tipo === t ? 'ring-2 ring-blue-500 scale-105' : 'opacity-60 hover:opacity-100'}`}>
              {TIPOS_EVENTO[t].label}
            </button>
          ))}
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className={labelCls}>TÍTULO *</label>
            <input required value={d.titulo} onChange={(e) => set('titulo', e.target.value.toUpperCase())} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>CAPILLA *</label>
            <select required value={d.capilla} onChange={(e) => set('capilla', e.target.value)} className={inputCls}>
              {capillas.map((c) => <option key={c.id} value={c.id}>{c.nombre}</option>)}
            </select>
          </div>
        </div>
        <div className="grid grid-cols-4 gap-3">
          <div>
            <label className={labelCls}>FECHA *</label>
            <input type="date" required value={d.fecha} onChange={(e) => set('fecha', e.target.value)} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>HORA *</label>
            <input type="time" required value={d.hora} onChange={(e) => set('hora', e.target.value)} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>DURACIÓN (MIN)</label>
            <input type="number" min={1} max={720} value={d.duracion_minutos} onChange={(e) => set('duracion_minutos', e.target.value)} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>SACERDOTE</label>
            <select value={d.sacerdote} onChange={(e) => set('sacerdote', e.target.value)} className={inputCls}>
              <option value="">— SIN ASIGNAR —</option>
              {sacerdotes.map((s) => <option key={s.id} value={s.id}>{s.nombre_completo || `${s.nombres} ${s.apellido_paterno}`}</option>)}
            </select>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className={labelCls}>INTENCIÓN</label>
            <textarea rows={2} value={d.intencion} onChange={(e) => set('intencion', e.target.value.toUpperCase())} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>SOLICITANTE</label>
            <input value={d.solicitante} onChange={(e) => set('solicitante', e.target.value.toUpperCase())} className={inputCls} />
            <label className={`${labelCls} mt-2`}>OBSERVACIONES</label>
            <input value={d.observaciones} onChange={(e) => set('observaciones', e.target.value.toUpperCase())} className={inputCls} />
          </div>
        </div>
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">CANCELAR</button>
          <button type="submit" disabled={guardando} className="px-5 py-2 text-sm font-bold rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white shadow-md flex items-center gap-2 cursor-pointer">
            <Save className="w-4 h-4" /> {guardando ? 'GUARDANDO...' : 'GUARDAR'}
          </button>
        </div>
      </form>
    </Fondo>
  );
};

interface DetalleProps {
  evento: EventoLiturgico;
  puedeEditar: boolean;
  puedeCancelar: boolean;
  ocupado: boolean;
  onClose: () => void;
  onEditar: () => void;
  onCelebrado: () => void;
  onCancelar: (motivo: string) => void;
}

export const EventoDetalleModal: React.FC<DetalleProps> = ({ evento: e, puedeEditar, puedeCancelar, ocupado, onClose, onEditar, onCelebrado, onCancelar }) => {
  const [motivo, setMotivo] = useState<string | null>(null);
  const programado = e.estado === 'PROGRAMADO';
  const yaPaso = new Date(e.fecha_hora_inicio) <= new Date();
  const fila = (label: string, valor?: string | null) =>
    valor ? <p><span className="text-slate-400">{label}: </span><span className="text-slate-800 dark:text-slate-200">{valor}</span></p> : null;
  return (
    <Fondo>
      <div className={caja}>
        <div className="flex items-start justify-between gap-3">
          <div>
            <span className={`inline-block px-2 py-0.5 rounded-md border text-[10px] font-black ${TIPOS_EVENTO[e.tipo].chip}`}>{TIPOS_EVENTO[e.tipo].label}</span>
            <h3 className="text-base text-slate-900 dark:text-slate-100 mt-1">{e.titulo}</h3>
          </div>
          <button type="button" onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"><X className="w-5 h-5" /></button>
        </div>
        <div className="grid grid-cols-2 gap-2 p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
          <p className="flex items-center gap-1.5"><Clock className="w-3.5 h-3.5 text-blue-600" />{new Date(e.fecha_hora_inicio).toLocaleDateString('es-BO', { weekday: 'long', day: 'numeric', month: 'long' })} · {hora(e.fecha_hora_inicio)}–{hora(e.fecha_hora_fin)}</p>
          <p className="flex items-center gap-1.5"><MapPin className="w-3.5 h-3.5 text-blue-600" />{e.capilla_nombre}</p>
          <p className="flex items-center gap-1.5"><User className="w-3.5 h-3.5 text-blue-600" />{e.sacerdote_nombre || 'SIN SACERDOTE ASIGNADO'}</p>
          <p className={e.estado === 'CANCELADO' ? 'text-rose-600' : e.estado === 'CELEBRADO' ? 'text-emerald-600' : 'text-blue-600'}>{e.estado}</p>
        </div>
        <div className="space-y-1">
          {fila('INTENCIÓN', e.intencion)}
          {fila('SOLICITANTE', e.solicitante)}
          {fila('OBSERVACIONES', e.observaciones)}
          {fila('REGISTRADO POR', e.registrado_por_username)}
        </div>
        {motivo !== null && (
          <div className="flex gap-2">
            <input autoFocus value={motivo} onChange={(ev) => setMotivo(ev.target.value.toUpperCase())} placeholder="MOTIVO DE LA CANCELACIÓN" className={inputCls} />
            <button type="button" disabled={ocupado} onClick={() => onCancelar(motivo)} className="px-4 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-black cursor-pointer disabled:opacity-50">CONFIRMAR</button>
          </div>
        )}
        <div className="flex flex-wrap justify-end gap-2">
          {programado && puedeCancelar && motivo === null && (
            <button type="button" onClick={() => setMotivo('')} className="px-3 py-2 rounded-xl text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30 flex items-center gap-1.5 cursor-pointer"><Ban className="w-4 h-4" /> CANCELAR EVENTO</button>
          )}
          {programado && puedeEditar && yaPaso && (
            <button type="button" disabled={ocupado} onClick={onCelebrado} className="px-3 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white flex items-center gap-1.5 cursor-pointer disabled:opacity-50"><CheckCircle2 className="w-4 h-4" /> MARCAR CELEBRADO</button>
          )}
          {programado && puedeEditar && (
            <button type="button" onClick={onEditar} className="px-3 py-2 rounded-xl bg-amber-500 hover:bg-amber-600 text-slate-950 flex items-center gap-1.5 cursor-pointer"><Edit3 className="w-4 h-4" /> EDITAR</button>
          )}
        </div>
      </div>
    </Fondo>
  );
};
