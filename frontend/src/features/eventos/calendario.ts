import type { EventoLiturgico, TipoEvento } from '../../domain/types';

export const TIPOS_EVENTO: Record<TipoEvento, { label: string; chip: string; punto: string }> = {
  MISA: { label: 'MISA', chip: 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300 border-blue-300 dark:border-blue-800', punto: 'bg-blue-500' },
  MISA_DIFUNTOS: { label: 'DIFUNTOS', chip: 'bg-slate-200 text-slate-800 dark:bg-slate-800 dark:text-slate-200 border-slate-400 dark:border-slate-600', punto: 'bg-slate-500' },
  MISA_SALUD: { label: 'SALUD', chip: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800', punto: 'bg-emerald-500' },
  ACCION_GRACIAS: { label: 'ACCIÓN DE GRACIAS', chip: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300 border-amber-300 dark:border-amber-800', punto: 'bg-amber-500' },
  BAUTISMO_COLECTIVO: { label: 'BAUTISMOS', chip: 'bg-sky-100 text-sky-800 dark:bg-sky-950 dark:text-sky-300 border-sky-300 dark:border-sky-800', punto: 'bg-sky-500' },
  PRIMERA_COMUNION: { label: 'PRIMERA COMUNIÓN', chip: 'bg-violet-100 text-violet-800 dark:bg-violet-950 dark:text-violet-300 border-violet-300 dark:border-violet-800', punto: 'bg-violet-500' },
  CONFIRMACION: { label: 'CONFIRMACIÓN', chip: 'bg-orange-100 text-orange-800 dark:bg-orange-950 dark:text-orange-300 border-orange-300 dark:border-orange-800', punto: 'bg-orange-500' },
  MATRIMONIO: { label: 'MATRIMONIO', chip: 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300 border-rose-300 dark:border-rose-800', punto: 'bg-rose-500' },
  OTRO: { label: 'OTRO', chip: 'bg-teal-100 text-teal-800 dark:bg-teal-950 dark:text-teal-300 border-teal-300 dark:border-teal-800', punto: 'bg-teal-500' },
};

export const DIAS = ['LUN', 'MAR', 'MIÉ', 'JUE', 'VIE', 'SÁB', 'DOM'];
export const MESES = ['ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO', 'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE'];

const pad = (n: number) => String(n).padStart(2, '0');
export const ymd = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const hora = (iso: string) => {
  const d = new Date(iso);
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
};
export const sumarDias = (d: Date, n: number) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
/** Lunes de la semana de d */
export const lunes = (d: Date) => sumarDias(d, -((d.getDay() + 6) % 7));
export const mismoDia = (a: Date, b: Date) => ymd(a) === ymd(b);

/** 6 semanas que cubren el mes (empiezan en lunes) */
export const diasDelMes = (ref: Date) => {
  const inicio = lunes(new Date(ref.getFullYear(), ref.getMonth(), 1));
  return Array.from({ length: 42 }, (_, i) => sumarDias(inicio, i));
};

export const porDia = (eventos: EventoLiturgico[]) => {
  const m = new Map<string, EventoLiturgico[]>();
  for (const e of eventos) {
    const k = ymd(new Date(e.fecha_hora_inicio));
    m.set(k, [...(m.get(k) || []), e]);
  }
  return m;
};
