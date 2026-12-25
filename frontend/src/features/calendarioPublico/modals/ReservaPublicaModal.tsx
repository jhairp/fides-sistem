import React, { useMemo, useState } from 'react';
import { CalendarPlus, MessageCircle, X } from 'lucide-react';
import type { CapillaPublica } from '../../../domain/types';
import { useAuth } from '../../../hooks/useAuth';
import { Fondo } from '../../eventos/EventoModales';
import { CAJA_MODAL, bs } from '../../eventos/calendario';
import { inputCls, labelCls } from '../../partidas/utils';

export interface EspacioElegido {
  inicio: Date;
  tipo_evento_capilla?: string; // misa fija o evento: tipo fijo
  evento?: string; // misa existente con lugar para más intenciones
}

export interface SolicitudPublica {
  evento?: string;
  capilla?: string;
  tipo_evento_capilla?: string;
  fecha_hora_inicio?: string;
  solicitante_nombre: string;
  solicitante_telefono: string;
  intencion: string;
  cantidad: number;
  observaciones: string;
  origen: 'WEB' | 'WHATSAPP';
}

interface Props {
  capilla: CapillaPublica;
  espacio: EspacioElegido;
  enviando: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (s: SolicitudPublica, textoWhatsapp: string) => void;
}

const pad = (n: number) => String(n).padStart(2, '0');

/** Solicitud del feligrés: queda SOLICITADA y no aparta el horario hasta que se pague en la capilla. */
export const ReservaPublicaModal: React.FC<Props> = ({ capilla, espacio, enviando, error, onClose, onSubmit }) => {
  const { user } = useAuth();
  const p = user?.persona;
  const [d, setD] = useState({
    // Se llega desde «Reservar misa»: se propone una misa antes que otro tipo
    tipo: espacio.tipo_evento_capilla || (capilla.ofertas.find((o) => o.tipo_codigo.startsWith('MISA') && Number(o.precio) > 0)
      || capilla.ofertas.find((o) => Number(o.precio) > 0))?.id || '',
    fecha: `${espacio.inicio.getFullYear()}-${pad(espacio.inicio.getMonth() + 1)}-${pad(espacio.inicio.getDate())}`,
    hora: `${pad(espacio.inicio.getHours())}:${pad(espacio.inicio.getMinutes())}`,
    nombre: (p?.nombre_completo || [p?.nombres, p?.apellido_paterno, p?.apellido_materno].filter(Boolean).join(' ')).toUpperCase(),
    telefono: p?.telefono || '',
    intencion: '',
    cantidad: 1,
    nota: '',
  });
  const set = (k: keyof typeof d, v: string | number) => setD((x) => ({ ...x, [k]: v }));
  const oferta = useMemo(() => capilla.ofertas.find((o) => o.id === d.tipo), [capilla, d.tipo]);
  const fijo = !!(espacio.tipo_evento_capilla || espacio.evento);

  const enviar = (origen: 'WEB' | 'WHATSAPP') => {
    const base = {
      solicitante_nombre: d.nombre, solicitante_telefono: d.telefono, intencion: d.intencion,
      cantidad: Number(d.cantidad) || 1, observaciones: d.nota, origen,
    };
    const s: SolicitudPublica = espacio.evento
      ? { ...base, evento: espacio.evento }
      : { ...base, capilla: capilla.id, tipo_evento_capilla: d.tipo, fecha_hora_inicio: new Date(`${d.fecha}T${d.hora}`).toISOString() };
    const texto = [
      `HOLA, QUIERO RESERVAR EN ${capilla.nombre}:`,
      `${oferta?.tipo_nombre || ''} EL ${d.fecha.split('-').reverse().join('/')} A LAS ${d.hora}`,
      `NOMBRE: ${d.nombre}`,
      d.telefono && `TELÉFONO: ${d.telefono}`,
      d.intencion && `INTENCIÓN: ${d.intencion}`,
      `CANTIDAD: ${d.cantidad}`,
      d.nota && `NOTA: ${d.nota}`,
    ].filter(Boolean).join('\n');
    onSubmit(s, texto);
  };

  const listo = !!d.tipo && !!d.nombre.trim() && !!d.fecha && !!d.hora && !enviando;

  return (
    <Fondo>
      <form className={CAJA_MODAL} onSubmit={(e) => { e.preventDefault(); if (listo) enviar('WEB'); }}>
        <div className="flex items-start justify-between gap-2">
          <div>
            <h3 className="text-sm font-black text-slate-900 dark:text-slate-100 flex items-center gap-2"><CalendarPlus className="w-4 h-4 text-blue-600" /> RESERVAR</h3>
            <p className="text-[11px] text-slate-500 mt-0.5">{capilla.nombre}</p>
          </div>
          <button type="button" onClick={onClose} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"><X className="w-4 h-4" /></button>
        </div>

        {error && <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400">{error}</div>}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="sm:col-span-2">
            <label className={labelCls}>TIPO DE EVENTO *</label>
            <select className={inputCls} value={d.tipo} onChange={(e) => set('tipo', e.target.value)} disabled={fijo} required>
              <option value="">ELIJA UN TIPO</option>
              {capilla.ofertas.map((o) => <option key={o.id} value={o.id}>{o.tipo_nombre} · {bs(o.precio)}</option>)}
            </select>
          </div>
          <div>
            <label className={labelCls}>FECHA *</label>
            <input type="date" className={inputCls} value={d.fecha} onChange={(e) => set('fecha', e.target.value)} disabled={fijo} required />
          </div>
          <div>
            <label className={labelCls}>HORA *</label>
            <input type="time" className={inputCls} value={d.hora} onChange={(e) => set('hora', e.target.value)} disabled={fijo} required />
          </div>
          <div>
            <label className={labelCls}>NOMBRE DEL SOLICITANTE *</label>
            <input className={inputCls} value={d.nombre} onChange={(e) => set('nombre', e.target.value.toUpperCase())} required maxLength={150} />
          </div>
          <div>
            <label className={labelCls}>TELÉFONO</label>
            <input className={inputCls} value={d.telefono} onChange={(e) => set('telefono', e.target.value)} maxLength={20} inputMode="tel" />
          </div>
          <div className="sm:col-span-2">
            <label className={labelCls}>INTENCIÓN (POR QUIÉN SE OFRECE)</label>
            <input className={inputCls} value={d.intencion} onChange={(e) => set('intencion', e.target.value.toUpperCase())} />
          </div>
          <div>
            <label className={labelCls}>CANTIDAD</label>
            <input type="number" min={1} max={50} className={inputCls} value={d.cantidad} onChange={(e) => set('cantidad', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>NOTA</label>
            <input className={inputCls} value={d.nota} onChange={(e) => set('nota', e.target.value.toUpperCase())} />
          </div>
        </div>

        <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-amber-800 dark:text-amber-300 normal-case font-semibold">
          {oferta && <p className="font-black uppercase mb-1">TOTAL: {bs(Number(oferta.precio) * (Number(d.cantidad) || 1))}</p>}
          Tu reserva queda como solicitud y se confirma al pagar en la capilla (QR o efectivo). Hasta entonces el horario no queda apartado.
        </div>

        <div className="flex justify-between gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
          <button type="submit" disabled={!listo} className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white font-semibold cursor-pointer">
            {enviando ? 'Enviando...' : 'Reservar'}
          </button>
        </div>
        <button type="button" disabled={!listo} onClick={() => enviar('WHATSAPP')}
          className="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white font-black shadow-md flex items-center justify-center gap-2 cursor-pointer">
          <MessageCircle className="w-4 h-4" /> Reservar por WhatsApp
        </button>
      </form>
    </Fondo>
  );
};
