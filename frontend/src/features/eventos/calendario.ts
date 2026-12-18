import type { BloqueoCalendario, CategoriaTipoEvento, EventoLiturgico } from '../../domain/types';

type Estilo = { chip: string; punto: string };
// Clases completas escritas para que Tailwind las genere
const ESTILOS: Record<string, Estilo> = {
  MISA: { chip: 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300 border-blue-300 dark:border-blue-800', punto: 'bg-blue-500' },
  MISA_DIFUNTO: { chip: 'bg-slate-200 text-slate-800 dark:bg-slate-800 dark:text-slate-200 border-slate-400 dark:border-slate-600', punto: 'bg-slate-500' },
  MISA_SALUD: { chip: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800', punto: 'bg-emerald-500' },
  MISA_FIESTA: { chip: 'bg-fuchsia-100 text-fuchsia-800 dark:bg-fuchsia-950 dark:text-fuchsia-300 border-fuchsia-300 dark:border-fuchsia-800', punto: 'bg-fuchsia-500' },
  MISA_PRESTES_MAYORES: { chip: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-950 dark:text-yellow-300 border-yellow-300 dark:border-yellow-800', punto: 'bg-yellow-500' },
  ACCION_GRACIAS: { chip: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300 border-amber-300 dark:border-amber-800', punto: 'bg-amber-500' },
  BAUTISMO: { chip: 'bg-sky-100 text-sky-800 dark:bg-sky-950 dark:text-sky-300 border-sky-300 dark:border-sky-800', punto: 'bg-sky-500' },
  PRIMERA_COMUNION: { chip: 'bg-violet-100 text-violet-800 dark:bg-violet-950 dark:text-violet-300 border-violet-300 dark:border-violet-800', punto: 'bg-violet-500' },
  CONFIRMACION: { chip: 'bg-orange-100 text-orange-800 dark:bg-orange-950 dark:text-orange-300 border-orange-300 dark:border-orange-800', punto: 'bg-orange-500' },
  MATRIMONIO: { chip: 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300 border-rose-300 dark:border-rose-800', punto: 'bg-rose-500' },
};
const POR_DEFECTO: Estilo = { chip: 'bg-teal-100 text-teal-800 dark:bg-teal-950 dark:text-teal-300 border-teal-300 dark:border-teal-800', punto: 'bg-teal-500' };

/** Colores del tipo de evento por su código; los tipos nuevos usan el color por defecto */
export const estiloTipo = (codigo?: string): Estilo => (codigo && ESTILOS[codigo]) || POR_DEFECTO;

export const CATEGORIAS_TIPO: { value: CategoriaTipoEvento; label: string }[] = [
  { value: 'MISA', label: 'MISA' },
  { value: 'SACRAMENTO', label: 'SACRAMENTO' },
  { value: 'BENDICION', label: 'BENDICIÓN' },
  { value: 'OTRO', label: 'OTRO' },
];

/** Contenedor de los modales del calendario (eventos y horarios) */
export const CAJA_MODAL = 'relative w-full max-w-2xl max-h-[92vh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 space-y-4 text-xs uppercase font-bold';

export const bs = (monto?: string | number | null) => `Bs ${Number(monto || 0).toLocaleString('es-BO', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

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

export const DIAS_LARGOS = ['LUNES', 'MARTES', 'MIÉRCOLES', 'JUEVES', 'VIERNES', 'SÁBADO', 'DOMINGO'];

/** Bloqueos que tocan el día local d */
export const bloqueosDelDia = (bloqueos: BloqueoCalendario[], d: Date) => {
  const ini = new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const fin = sumarDias(ini, 1);
  return bloqueos.filter((b) => new Date(b.inicio) < fin && new Date(b.fin) > ini);
};

/** Pago parcial: el mismo color del tipo, más tenue y con borde discontinuo; pagado o sin reservas: sólido */
export const estiloPago = (e: EventoLiturgico) => (e.estado_pago === 'PAGO_PARCIAL' ? 'opacity-60 border-dashed border-2' : '');
