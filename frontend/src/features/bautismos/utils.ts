import type { PersonaNombre } from '../../domain/types';

export const inputCls =
  'w-full p-2.5 rounded-xl bg-blue-50/50 dark:bg-slate-800 border border-blue-100 dark:border-slate-700 text-slate-900 dark:text-slate-100 uppercase';

export const nombreDe = (p?: PersonaNombre | null) =>
  p ? `${p.nombres} ${p.apellido_paterno || ''} ${p.apellido_materno || ''}`.replace(/\s+/g, ' ').trim() : '';

export const fechaDMY = (iso?: string | null) => (iso ? iso.split('-').reverse().join('-') : '');
