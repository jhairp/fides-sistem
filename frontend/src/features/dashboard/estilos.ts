export interface Serie { clave: string; nombre: string; relleno: string; trazo: string; muestra: string }

/** Colores de la marca para las series. Cada sacramento y cada rubro conserva siempre el suyo. */
export const COLOR = {
  azul: { relleno: 'fill-azul dark:fill-blue-400', trazo: 'stroke-azul dark:stroke-blue-400', muestra: 'bg-azul dark:bg-blue-400' },
  celeste: { relleno: 'fill-celeste dark:fill-teal-600', trazo: 'stroke-celeste dark:stroke-teal-600', muestra: 'bg-celeste dark:bg-teal-600' },
  marino: { relleno: 'fill-blue-950 dark:fill-blue-200', trazo: 'stroke-blue-950 dark:stroke-blue-200', muestra: 'bg-blue-950 dark:bg-blue-200' },
  claro: { relleno: 'fill-blue-300 dark:fill-blue-700', trazo: 'stroke-blue-300 dark:stroke-blue-700', muestra: 'bg-blue-300 dark:bg-blue-700' },
};

export const fmt = (n: number) => n.toLocaleString('es-BO');
