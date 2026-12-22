import type { PersonaNombre } from '../../domain/types';

export const inputCls =
  'w-full p-2.5 rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-slate-900 dark:text-slate-100 uppercase';

// Altura fija de dos líneas, texto pegado abajo: todas las casillas de una fila quedan a la misma altura
// aunque una etiqueta ocupe dos líneas (ej. "APELLIDO PATERNO *" en pantallas angostas)
export const labelCls = 'text-xs font-medium leading-tight text-texto dark:text-slate-300 mb-1 min-h-[2.2rem] flex items-end';

export const nombreVacio = (p?: PersonaNombre | null): PersonaNombre => ({
  nombres: p?.nombres || '',
  apellido_paterno: p?.apellido_paterno || '',
  apellido_materno: p?.apellido_materno || '',
});

export const nombreDe = (p?: PersonaNombre | null) =>
  p ? `${p.nombres} ${p.apellido_paterno || ''} ${p.apellido_materno || ''}`.replace(/\s+/g, ' ').trim() : '';

export const fechaDMY = (iso?: string | null) => (iso ? iso.split('-').reverse().join('-') : '');

// Botones cuadrados de solo ícono, mismo tamaño que EditButton
export const btnIcono =
  'w-9 h-9 [&>svg]:w-4.5 [&>svg]:h-4.5 inline-flex items-center justify-center rounded-lg text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 transition-colors cursor-pointer';
