import type { PersonaNombre } from '../../domain/types';

export const inputCls =
  'w-full p-2.5 rounded-xl bg-blue-50/50 dark:bg-slate-800 border border-blue-100 dark:border-slate-700 text-slate-900 dark:text-slate-100 uppercase';

export const labelCls = 'text-[10px] text-slate-400 block mb-1';

export const nombreVacio = (p?: PersonaNombre | null): PersonaNombre => ({
  nombres: p?.nombres || '',
  apellido_paterno: p?.apellido_paterno || '',
  apellido_materno: p?.apellido_materno || '',
});

export const nombreDe = (p?: PersonaNombre | null) =>
  p ? `${p.nombres} ${p.apellido_paterno || ''} ${p.apellido_materno || ''}`.replace(/\s+/g, ' ').trim() : '';

export const fechaDMY = (iso?: string | null) => (iso ? iso.split('-').reverse().join('-') : '');

// Botones cuadrados de solo ícono, mismo tamaño que EditButton
export const btnIcono = (color: string) =>
  `w-8 h-8 flex items-center justify-center rounded-lg text-white ${color} hover:bg-slate-300 dark:hover:bg-slate-600 hover:text-slate-700 dark:hover:text-white transition-all cursor-pointer`;
