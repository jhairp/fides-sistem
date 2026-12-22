const SIGLAS = new Set(['CI', 'OCR', 'IA', 'QR', 'PDF', 'CSV', 'ID', 'IP']);

/** Pasa un rótulo escrito en mayúsculas a mayúscula inicial. Es solo para etiquetas de interfaz: los datos no se tocan. */
export const oracion = (texto: string): string => {
  if (texto !== texto.toUpperCase()) return texto;
  const minusculas = texto.replace(/[\p{L}]+/gu, (p) => (SIGLAS.has(p) ? p : p.toLowerCase()));
  return minusculas.replace(/\p{L}/u, (l) => l.toUpperCase());
};

const NEXOS = new Set(['de', 'del', 'la', 'las', 'los', 'el', 'y', 'e']);

/** Muestra un nombre guardado en mayúsculas como nombre propio: «JUAN DE LA CRUZ» pasa a «Juan de la Cruz». */
export const nombrePropio = (nombre?: string | null): string =>
  (nombre ?? '')
    .toLowerCase()
    .split(/\s+/)
    .map((p, i) => (i > 0 && NEXOS.has(p) ? p : p.replace(/^\p{L}/u, (l) => l.toUpperCase())))
    .join(' ')
    .trim();
