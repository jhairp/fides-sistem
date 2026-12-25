import React from 'react';
import { Ban, CalendarCheck, Plus } from 'lucide-react';
import type { SemanaPublica } from '../../../domain/types';
import { DIAS, DIAS_LARGOS, MESES, bs, diasDelMes, estiloTipo, hora, sumarDias, ymd } from '../../eventos/calendario';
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

const HORA = 3600000;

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
    // Un espacio por cada hora en punto con 1 hora libre por delante (las misas duran 1 hora)
    const desde = new Date(Math.max(new Date(l.inicio).getTime(), ahora.getTime()));
    if (desde.getMinutes() || desde.getSeconds() || desde.getMilliseconds()) desde.setHours(desde.getHours() + 1, 0, 0, 0);
    for (let t = desde.getTime(); t + HORA <= new Date(l.fin).getTime(); t += HORA) {
      const inicio = new Date(t);
      items.push({ clave: `l${i}-${t}`, inicio: inicio.toISOString(), fin: new Date(t + HORA).toISOString(), clase: 'libre', texto: 'ESPACIO LIBRE', espacio: { inicio } });
    }
  });
  return items.sort((a, b) => a.inicio.localeCompare(b.inicio));
};

const estilo = (it: Item) => {
  if (it.clase === 'bloqueo') return 'bg-slate-200 dark:bg-slate-800 text-slate-500 border-slate-300 dark:border-slate-700 line-through decoration-slate-400';
  if (it.clase === 'libre') return 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800 border-dashed';
  return `${estiloTipo(it.tipo_codigo).chip} ${it.parcial ? 'opacity-60 border-dashed border-2' : ''}`;
};

/** Un horario: botón si se puede reservar (libre o misa con intenciones), si no solo informativo */
const ItemHorario: React.FC<{ it: Item; onElegir: (e: EspacioElegido) => void }> = ({ it, onElegir }) => {
  const contenido = (
    <>
      <span className="font-black">{it.clase === 'bloqueo' ? <Ban className="w-3 h-3 inline mr-1" /> : `${hora(it.inicio)}${it.clase === 'libre' ? ` - ${hora(it.fin)}` : ''} `}</span>
      {it.texto}
      {it.detalle && <span className="block text-[9px] opacity-80">{it.parcial ? 'ANTICIPO PAGADO' : it.detalle}</span>}
    </>
  );
  const cls = `w-full text-left px-2 py-1.5 rounded-lg border text-[10px] font-bold uppercase ${estilo(it)}`;
  return it.espacio ? (
    <button type="button" onClick={() => onElegir(it.espacio!)} className={`${cls} hover:ring-2 hover:ring-blue-400 cursor-pointer flex items-start gap-1`}>
      {it.clase === 'libre' ? <Plus className="w-3 h-3 mt-0.5 shrink-0" /> : <CalendarCheck className="w-3 h-3 mt-0.5 shrink-0" />}
      <span>{contenido}</span>
    </button>
  ) : <div className={cls}>{contenido}</div>;
};

const nombreDia = (d: Date) => DIAS_LARGOS[(d.getDay() + 6) % 7];
const colorDia = (d: Date, ahora: Date) => (ymd(d) === ymd(ahora) ? 'text-blue-600 dark:text-blue-400' : 'text-slate-500');

interface Props {
  datos: SemanaPublica;
  desde: Date;
  onElegir: (e: EspacioElegido) => void;
}

/** Semana de lunes a domingo en tarjetas por día. */
export const VistaSemanaPublica: React.FC<Props> = ({ datos, desde, onElegir }) => {
  const ahora = new Date();
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7 gap-2">
      {Array.from({ length: 7 }, (_, i) => sumarDias(desde, i)).map((dia) => {
        const items = itemsDelDia(datos, dia, ahora);
        return (
          <div key={ymd(dia)} className={`rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 p-2 space-y-1.5 ${ymd(dia) < ymd(ahora) ? 'opacity-50' : ''}`}>
            <div className={`text-[11px] font-black uppercase px-1 ${colorDia(dia, ahora)}`}>{nombreDia(dia)} {dia.getDate()}</div>
            {!items.length && <p className="text-[10px] text-slate-400 px-1">SIN HORARIOS</p>}
            {items.map((it) => <ItemHorario key={it.clave} it={it} onElegir={onElegir} />)}
          </div>
        );
      })}
    </div>
  );
};

/** Mes en 6 semanas: misas y celebraciones del día y cuántos espacios libres quedan; tocar un día abre su semana. */
export const VistaMesPublica: React.FC<{ datos: SemanaPublica; mes: Date; onDia: (d: Date) => void }> = ({ datos, mes, onDia }) => {
  const ahora = new Date();
  return (
    <div className="rounded-2xl overflow-hidden border border-blue-100 dark:border-slate-800 bg-white dark:bg-slate-900">
      <div className="grid grid-cols-7 bg-blue-50 dark:bg-slate-800/70">
        {DIAS.map((d) => <div key={d} className="py-2 text-center text-[10px] font-black text-slate-500 dark:text-slate-400">{d}</div>)}
      </div>
      <div className="grid grid-cols-7">
        {diasDelMes(mes).map((dia) => {
          const items = itemsDelDia(datos, dia, ahora);
          const libres = items.filter((it) => it.clase === 'libre').length;
          const ocupados = items.filter((it) => it.clase !== 'libre');
          const fuera = dia.getMonth() !== mes.getMonth();
          const esHoy = ymd(dia) === ymd(ahora);
          return (
            <button key={ymd(dia)} type="button" onClick={() => onDia(dia)} title="VER LA SEMANA DE ESTE DÍA"
              className={`min-h-16 sm:min-h-28 p-1 sm:p-1.5 border-t border-l border-blue-50 dark:border-slate-800 flex flex-col items-start gap-1 text-left cursor-pointer hover:bg-blue-50/60 dark:hover:bg-slate-800/40 ${fuera ? 'bg-slate-50/70 dark:bg-slate-950/40' : ''} ${ymd(dia) < ymd(ahora) ? 'opacity-50' : ''}`}>
              <span className={`w-6 h-6 flex items-center justify-center rounded-full text-[11px] font-black ${esHoy ? 'bg-blue-600 text-white' : fuera ? 'text-slate-300 dark:text-slate-600' : 'text-slate-700 dark:text-slate-300'}`}>
                {dia.getDate()}
              </span>
              {/* En celular solo indicadores; desde sm, los horarios */}
              <div className="flex flex-wrap gap-0.5 sm:hidden">
                {ocupados.slice(0, 4).map((it) => <span key={it.clave} className={`w-1.5 h-1.5 rounded-full ${it.clase === 'bloqueo' ? 'bg-slate-400' : 'bg-blue-500'}`} />)}
                {libres > 0 && <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />}
              </div>
              <div className="hidden sm:block w-full space-y-0.5">
                {ocupados.slice(0, 3).map((it) => (
                  <div key={it.clave} className={`px-1.5 py-0.5 rounded-md border text-[10px] font-bold truncate ${estilo(it)}`}>
                    {it.clase !== 'bloqueo' && <span className="font-mono">{hora(it.inicio)} </span>}{it.texto}
                  </div>
                ))}
                {ocupados.length > 3 && <p className="text-[10px] font-bold text-blue-600 dark:text-blue-400 px-1">+{ocupados.length - 3} más</p>}
                {libres > 0 && <p className="text-[10px] font-black text-emerald-600 dark:text-emerald-400 px-1">{libres} {libres === 1 ? 'espacio libre' : 'espacios libres'}</p>}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
};

/** Lista cronológica de los próximos días agrupada por día (solo días con horarios). */
export const VistaAgendaPublica: React.FC<Props & { dias: number }> = ({ datos, desde, dias, onElegir }) => {
  const ahora = new Date();
  const grupos = Array.from({ length: dias }, (_, i) => sumarDias(desde, i))
    .map((dia) => ({ dia, items: itemsDelDia(datos, dia, ahora) }))
    .filter((g) => g.items.length);
  if (!grupos.length) return <p className="text-xs text-slate-400 px-2">SIN HORARIOS EN ESTAS FECHAS.</p>;
  return (
    <div className="space-y-2">
      {grupos.map(({ dia, items }) => (
        <div key={ymd(dia)} className="rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 p-3 grid grid-cols-1 sm:grid-cols-[10rem_1fr] gap-2">
          <div className={`text-[11px] font-black uppercase ${colorDia(dia, ahora)}`}>{nombreDia(dia)} {dia.getDate()} DE {MESES[dia.getMonth()]}</div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-1.5">
            {items.map((it) => <ItemHorario key={it.clave} it={it} onElegir={onElegir} />)}
          </div>
        </div>
      ))}
    </div>
  );
};
