import React from 'react';
import { Ban, CalendarCheck, Plus } from 'lucide-react';
import type { SemanaPublica } from '../../../domain/types';
import { DIAS_LARGOS, bs, estiloTipo, hora, sumarDias, ymd } from '../../eventos/calendario';
import type { EspacioElegido } from '../modals/ReservaPublicaModal';

interface Item {
  clave: string;
  inicio: string;
  fin: string;
  clase: 'bloqueo' | 'misa' | 'evento' | 'libre';
  texto: string;
  detalle?: string;
  tipo_codigo?: string;
  parcial?: boolean;
  espacio?: EspacioElegido; // undefined = no se puede reservar
}

const MOTIVOS: Record<string, string> = {
  CANCELACION: 'CANCELADO', FERIADO: 'FERIADO', RETIRO: 'RETIRO', MANTENIMIENTO: 'MANTENIMIENTO', OTRO: 'NO DISPONIBLE',
};

/** Ítems de un día: bloqueos, misas fijas, celebraciones (pagadas sólidas, anticipos tenues) y espacios libres. */
const itemsDelDia = (s: SemanaPublica, dia: Date, ahora: Date): Item[] => {
  const ini = new Date(dia.getFullYear(), dia.getMonth(), dia.getDate());
  const fin = sumarDias(ini, 1);
  const toca = (a: string, b: string) => new Date(a) < fin && new Date(b) > ini;
  const futuro = (i: string) => new Date(i) > ahora;
  const items: Item[] = [];
  s.bloqueos.filter((b) => toca(b.inicio, b.fin)).forEach((b, i) => items.push({
    clave: `b${i}`, inicio: b.inicio, fin: b.fin, clase: 'bloqueo', texto: MOTIVOS[b.motivo] || 'NO DISPONIBLE',
  }));
  const eventos = s.eventos.filter((e) => toca(e.inicio, e.fin));
  eventos.forEach((e) => items.push({
    clave: e.id, inicio: e.inicio, fin: e.fin, clase: 'evento', texto: e.tipo_nombre, tipo_codigo: e.tipo_codigo,
    parcial: e.estado_pago === 'PAGO_PARCIAL',
    detalle: e.admite_varias_intenciones ? 'CON LUGAR PARA INTENCIONES' : 'RESERVADO',
    espacio: e.admite_varias_intenciones && e.estado === 'PROGRAMADO' && futuro(e.inicio)
      ? { inicio: new Date(e.inicio), evento: e.id, tipo_evento_capilla: e.tipo_evento_capilla } : undefined,
  }));
  s.misas.filter((m) => toca(m.inicio, m.fin))
    // Si ya hay una celebración de esa misa (con intenciones), se muestra solo esa
    .filter((m) => !eventos.some((e) => e.tipo_evento_capilla === m.tipo_evento_capilla && new Date(e.inicio).getTime() === new Date(m.inicio).getTime()))
    .forEach((m, i) => items.push({
      clave: `m${i}`, inicio: m.inicio, fin: m.fin, clase: 'misa', texto: m.tipo_nombre, tipo_codigo: m.tipo_codigo,
      detalle: m.admite_varias_intenciones ? `MISA FIJA · INTENCIÓN ${bs(m.precio)}` : 'MISA FIJA',
      espacio: m.admite_varias_intenciones && futuro(m.inicio)
        ? { inicio: new Date(m.inicio), tipo_evento_capilla: m.tipo_evento_capilla } : undefined,
    }));
  s.libres.filter((l) => toca(l.inicio, l.fin) && futuro(l.fin)).forEach((l, i) => {
    // El espacio libre de hoy empieza en la próxima hora en punto
    const desde = new Date(Math.max(new Date(l.inicio).getTime(), ahora.getTime()));
    if (desde > new Date(l.inicio)) desde.setHours(desde.getHours() + 1, 0, 0, 0);
    if (desde >= new Date(l.fin)) return;
    items.push({ clave: `l${i}`, inicio: desde.toISOString(), fin: l.fin, clase: 'libre', texto: 'ESPACIO LIBRE', espacio: { inicio: desde } });
  });
  return items.sort((a, b) => a.inicio.localeCompare(b.inicio));
};

const estilo = (it: Item) => {
  if (it.clase === 'bloqueo') return 'bg-slate-200 dark:bg-slate-800 text-slate-500 border-slate-300 dark:border-slate-700 line-through decoration-slate-400';
  if (it.clase === 'libre') return 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800 border-dashed';
  return `${estiloTipo(it.tipo_codigo).chip} ${it.parcial ? 'opacity-60 border-dashed border-2' : ''}`;
};

interface Props {
  semana: SemanaPublica;
  lunes: Date;
  onElegir: (e: EspacioElegido) => void;
}

export const SemanaPublicaGrid: React.FC<Props> = ({ semana, lunes, onElegir }) => {
  const ahora = new Date();
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7 gap-2">
      {Array.from({ length: 7 }, (_, i) => sumarDias(lunes, i)).map((dia, i) => {
        const items = itemsDelDia(semana, dia, ahora);
        const pasado = ymd(dia) < ymd(ahora);
        return (
          <div key={ymd(dia)} className={`rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 p-2 space-y-1.5 ${pasado ? 'opacity-50' : ''}`}>
            <div className={`text-[11px] font-black uppercase px-1 ${ymd(dia) === ymd(ahora) ? 'text-blue-600 dark:text-blue-400' : 'text-slate-500'}`}>
              {DIAS_LARGOS[i]} {dia.getDate()}
            </div>
            {!items.length && <p className="text-[10px] text-slate-400 px-1">SIN HORARIOS</p>}
            {items.map((it) => {
              const contenido = (
                <>
                  <span className="font-black">{it.clase === 'bloqueo' ? <Ban className="w-3 h-3 inline mr-1" /> : `${hora(it.inicio)}${it.clase === 'libre' ? ` - ${hora(it.fin)}` : ''} `}</span>
                  {it.texto}
                  {it.detalle && <span className="block text-[9px] opacity-80">{it.parcial ? 'ANTICIPO PAGADO' : it.detalle}</span>}
                </>
              );
              const cls = `w-full text-left px-2 py-1.5 rounded-lg border text-[10px] font-bold uppercase ${estilo(it)}`;
              return it.espacio ? (
                <button key={it.clave} type="button" onClick={() => onElegir(it.espacio!)} className={`${cls} hover:ring-2 hover:ring-blue-400 cursor-pointer flex items-start gap-1`}>
                  {it.clase === 'libre' ? <Plus className="w-3 h-3 mt-0.5 shrink-0" /> : <CalendarCheck className="w-3 h-3 mt-0.5 shrink-0" />}
                  <span>{contenido}</span>
                </button>
              ) : <div key={it.clave} className={cls}>{contenido}</div>;
            })}
          </div>
        );
      })}
    </div>
  );
};
