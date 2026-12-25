import type { ClaseHorario, Disponibilidad, EventoLiturgico, HorarioAtencion } from '../../domain/types';
import { sumarDias } from '../eventos/calendario';

/** Celdas de 30 minutos */
export const MIN_CELDA = 30;

export type ClaseCelda = 'bloqueo' | 'misa' | 'evento' | 'descanso' | 'libre' | 'fuera';

export interface Pieza {
  clase: Exclude<ClaseCelda, 'fuera'>;
  id: string;
  etiqueta: string;
  inicio: Date;
  fin: Date;
  codigo?: string; // tipo de evento (color)
  evento?: EventoLiturgico;
}

/** Colores por clase (clases completas para que Tailwind las genere) */
export const ESTILO_CELDA: Record<ClaseCelda, string> = {
  bloqueo: 'bg-[repeating-linear-gradient(135deg,var(--color-slate-300)_0_6px,var(--color-slate-200)_6px_12px)] dark:bg-[repeating-linear-gradient(135deg,var(--color-slate-700)_0_6px,var(--color-slate-800)_6px_12px)] text-slate-700 dark:text-slate-200',
  misa: 'bg-blue-200 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
  evento: '',
  descanso: 'bg-amber-50 text-amber-800 dark:bg-amber-950/40 dark:text-amber-300',
  libre: 'bg-emerald-50 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300',
  fuera: 'bg-white dark:bg-slate-900',
};

export const LEYENDA: { clase: ClaseCelda; texto: string }[] = [
  { clase: 'libre', texto: 'DISPONIBLE' },
  { clase: 'descanso', texto: 'DESCANSO / ALMUERZO' },
  { clase: 'misa', texto: 'MISA FIJA' },
  { clase: 'bloqueo', texto: 'BLOQUEADO' },
  { clase: 'fuera', texto: 'FUERA DE ATENCIÓN' },
];

/** Orden de prioridad: lo primero que cubre la celda es lo que se pinta */
const PRIORIDAD: Pieza['clase'][] = ['bloqueo', 'misa', 'evento', 'descanso', 'libre'];

const solapa = (a1: Date, a2: Date, b1: Date, b2: Date) => a1 < b2 && b1 < a2;

/** Piezas pintables de la semana a partir de la disponibilidad y los eventos */
export const piezasSemana = (disp: Disponibilidad | null, eventos: EventoLiturgico[]): Pieza[] => {
  if (!disp) return [];
  const d = (s: string) => new Date(s);
  const activos = eventos.filter((e) => e.estado !== 'CANCELADO');
  return [
    ...disp.bloqueos.map((b) => ({ clase: 'bloqueo' as const, id: b.id, inicio: d(b.inicio), fin: d(b.fin),
      etiqueta: `${b.motivo}${b.descripcion ? ` · ${b.descripcion}` : ''}${b.toda_la_parroquia ? ' · PARROQUIA' : ''}` })),
    ...disp.misas.map((m) => {
      const n = activos.filter((e) => solapa(d(e.fecha_hora_inicio), d(e.fecha_hora_fin), d(m.inicio), d(m.fin))).length;
      return { clase: 'misa' as const, id: m.horario_misa, inicio: d(m.inicio), fin: d(m.fin), codigo: m.tipo_codigo,
        etiqueta: `${m.tipo_nombre}${n ? ` · ${n} RESERVA${n > 1 ? 'S' : ''}` : ''}` };
    }),
    ...activos.map((e) => ({ clase: 'evento' as const, id: e.id, inicio: d(e.fecha_hora_inicio), fin: d(e.fecha_hora_fin),
      codigo: e.tipo_codigo, etiqueta: e.titulo, evento: e })),
    ...disp.descansos.map((x, i) => ({ clase: 'descanso' as const, id: `descanso-${i}`, inicio: d(x.inicio), fin: d(x.fin), etiqueta: 'DESCANSO' })),
    ...disp.libres.map((x, i) => ({ clase: 'libre' as const, id: `libre-${i}`, inicio: d(x.inicio), fin: d(x.fin), etiqueta: 'DISPONIBLE' })),
  ];
};

/** Pieza que se pinta en la celda [inicio, inicio + 30 min) */
export const piezaDeCelda = (piezas: Pieza[], inicio: Date): Pieza | null => {
  const fin = new Date(inicio.getTime() + MIN_CELDA * 60000);
  for (const clase of PRIORIDAD) {
    const p = piezas.find((x) => x.clase === clase && solapa(x.inicio, x.fin, inicio, fin));
    if (p) return p;
  }
  return null;
};

/** Inicio de la celda n del día */
export const inicioCelda = (dia: Date, horaInicial: number, n: number) =>
  new Date(dia.getFullYear(), dia.getMonth(), dia.getDate(), horaInicial, n * MIN_CELDA);

export const hhmm = (d: Date) => `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
export const corto = (h: string) => h.slice(0, 5);

export const NOMBRE_CLASE: Record<ClaseHorario, string> = { ATENCION: 'ATENCIÓN', DESCANSO: 'DESCANSO / ALMUERZO', OCASIONAL: 'OCASIONAL (SOLO PERSONAL)' };

/** Rango de horas visible: 06–22 por defecto, ampliado si alguna franja sale de él */
export const rangoHoras = (franjas: HorarioAtencion[]): [number, number] => {
  const activas = franjas.filter((f) => f.estado === 'ACTIVO');
  const desde = Math.min(6, ...activas.map((f) => Number(f.hora_inicio.slice(0, 2))));
  const hasta = Math.max(22, ...activas.map((f) => Math.ceil(Number(f.hora_fin.slice(0, 2)) + Number(f.hora_fin.slice(3, 5)) / 60)));
  return [desde, Math.min(24, hasta)];
};

export const diasSemana = (lunes: Date) => Array.from({ length: 7 }, (_, i) => sumarDias(lunes, i));

const sumarMin = (h: string, min: number) => {
  const t = Number(h.slice(0, 2)) * 60 + Number(h.slice(3, 5)) + min;
  return t >= 24 * 60 ? '24:00' : `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`;
};

// ---- Validaciones previas al envío (el backend vuelve a validar todo) ----

const activasDelDia = (filas: HorarioAtencion[], dia: number, excluir?: string) =>
  filas.filter((f) => f.estado === 'ACTIVO' && f.dia_semana === dia && f.id !== excluir);

export const validarFranja = (f: { dia_semana: number; hora_inicio: string; hora_fin: string; clase: ClaseHorario }, filas: HorarioAtencion[], editId?: string) => {
  const errores: string[] = [];
  if (f.hora_fin <= f.hora_inicio) errores.push('LA HORA DE FIN DEBE SER POSTERIOR A LA DE INICIO.');
  const delDia = activasDelDia(filas, f.dia_semana, editId);
  if (delDia.some((o) => o.clase === f.clase && f.hora_inicio < corto(o.hora_fin) && corto(o.hora_inicio) < f.hora_fin)) {
    errores.push(`SE SOLAPA CON OTRA FRANJA DE ${NOMBRE_CLASE[f.clase]} ESE DÍA.`);
  }
  if (f.clase === 'DESCANSO' && !delDia.some((o) => o.clase === 'ATENCION' && corto(o.hora_inicio) <= f.hora_inicio && f.hora_fin <= corto(o.hora_fin))) {
    errores.push('EL DESCANSO DEBE ESTAR DENTRO DE UN HORARIO DE ATENCIÓN DE ESE DÍA.');
  }
  return errores;
};

export const validarMisa = (m: { dia_semana: number; hora: string; duracion: number; vigente_desde: string; vigente_hasta: string }, filas: HorarioAtencion[]) => {
  const errores: string[] = [];
  const fin = sumarMin(m.hora, m.duracion);
  if (!m.hora.endsWith(':00')) errores.push('LAS MISAS EMPIEZAN EN HORA EN PUNTO: 8:00, NO 8:15 NI 8:30.');
  if (fin === '24:00') errores.push('LA MISA NO PUEDE PASAR DE LA MEDIANOCHE.');
  if (m.vigente_hasta && m.vigente_desde && m.vigente_hasta < m.vigente_desde) errores.push('LA VIGENCIA FINAL DEBE SER POSTERIOR AL INICIO.');
  const configurado = filas.some((f) => f.estado === 'ACTIVO' && f.clase === 'ATENCION');
  if (configurado) {
    const delDia = activasDelDia(filas, m.dia_semana);
    if (!delDia.some((o) => o.clase === 'ATENCION' && corto(o.hora_inicio) <= m.hora && fin <= corto(o.hora_fin))) {
      errores.push(`LA MISA (${m.hora}–${fin}) DEBE ESTAR DENTRO DEL HORARIO DE ATENCIÓN DE ESE DÍA.`);
    }
    if (delDia.some((o) => o.clase === 'DESCANSO' && m.hora < corto(o.hora_fin) && corto(o.hora_inicio) < fin)) {
      errores.push('LA MISA COINCIDE CON UN DESCANSO.');
    }
  }
  return errores;
};

/** Para el bloqueo: fin > inicio y eventos ya cargados que lo impedirían */
export const validarBloqueo = (inicio: string, fin: string, eventos: EventoLiturgico[], capilla: string | null) => {
  const errores: string[] = [];
  if (!inicio || !fin || fin <= inicio) errores.push('EL FIN DEL BLOQUEO DEBE SER POSTERIOR AL INICIO.');
  const i = new Date(inicio);
  const f = new Date(fin);
  const choques = eventos.filter((e) => e.estado !== 'CANCELADO' && (!capilla || e.capilla === capilla)
    && solapa(new Date(e.fecha_hora_inicio), new Date(e.fecha_hora_fin), i, f));
  return { errores, choques };
};
