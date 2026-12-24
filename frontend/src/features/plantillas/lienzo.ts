import type { ElementoPlantilla, TipoPlantilla } from '../../domain/types';

/** Hoja A4 en mm. Debe coincidir con el generador de PDF del backend. */
export const HOJA = { ancho: 210, alto: 297 };
export const PT_A_MM = 25.4 / 72;
export const INTERLINEA = 1.2;

export const TIPOS_PLANTILLA: { value: TipoPlantilla; label: string }[] = [
  { value: 'BAUTISMO', label: 'BAUTISMO' },
  { value: 'MATRIMONIO', label: 'MATRIMONIO' },
  { value: 'COMUNION', label: 'PRIMERA COMUNIÓN' },
  { value: 'CONFIRMACION', label: 'CONFIRMACIÓN' },
];

export const etiquetaTipo = (t: TipoPlantilla) => TIPOS_PLANTILLA.find((x) => x.value === t)?.label || t;

/** Campo de la capilla que guarda su plantilla para cada sacramento. */
export const CAMPO_CAPILLA: Record<TipoPlantilla, 'plantilla_bautismo' | 'plantilla_matrimonio' | 'plantilla_comunion' | 'plantilla_confirmacion'> = {
  BAUTISMO: 'plantilla_bautismo',
  MATRIMONIO: 'plantilla_matrimonio',
  COMUNION: 'plantilla_comunion',
  CONFIRMACION: 'plantilla_confirmacion',
};

export const familia = (fuente?: string) =>
  fuente === 'Times' ? '"Times New Roman", Times, serif' : 'Helvetica, Arial, sans-serif';

let lienzoMedida: CanvasRenderingContext2D | null = null;

/** Ancho de un texto en puntos tipográficos con la fuente indicada. */
export const anchoPt = (texto: string, tamano: number, fuente?: string, negrita?: boolean, cursiva?: boolean) => {
  if (!texto) return 0;
  if (!lienzoMedida) lienzoMedida = document.createElement('canvas').getContext('2d');
  if (!lienzoMedida) return texto.length * tamano * 0.55;
  lienzoMedida.font = `${cursiva ? 'italic ' : ''}${negrita ? 'bold ' : ''}100px ${familia(fuente)}`;
  return (lienzoMedida.measureText(texto).width / 100) * tamano;
};

/** Tamaño de letra con el que etiqueta + valor caben en una línea de la caja (como en el PDF). */
export const tamanoQueCabe = (e: ElementoPlantilla, etiqueta: string, valor: string) => {
  let tam = e.tamano || 11;
  const limite = (e.ancho || 0) / PT_A_MM;
  if (!e.ajustar || limite <= 0) return tam;
  const prefijo = etiqueta ? `${etiqueta} ` : '';
  const anchoDe = (t: number) =>
    anchoPt(prefijo, t, e.fuente, e.etiqueta_negrita !== false, e.cursiva) + anchoPt(valor, t, e.fuente, e.negrita, e.cursiva);
  while (tam > 5 && anchoDe(tam) > limite) tam -= 0.25;
  return tam;
};

const nuevoId = (elementos: ElementoPlantilla[]) => {
  let n = elementos.length + 1;
  const usados = new Set(elementos.map((e) => e.id));
  while (usados.has(`e${n}`)) n += 1;
  return `e${n}`;
};

export const nuevoElemento = (
  tipo: ElementoPlantilla['tipo'], elementos: ElementoPlantilla[], x: number, y: number, campo?: string,
): ElementoPlantilla => {
  const id = nuevoId(elementos);
  if (tipo === 'linea') return { id, tipo, x, y, ancho: 60, grosor: 0.5, punteada: false, imprimir: true };
  const comun = { id, x, y, ancho: 0, tamano: 11, fuente: 'Helvetica' as const, negrita: false, cursiva: false, alineacion: 'izquierda' as const, imprimir: true };
  if (tipo === 'texto') return { ...comun, tipo, texto: 'TEXTO' };
  return { ...comun, tipo, campo, etiqueta: '', etiqueta_negrita: true, ajustar: false };
};

export const duplicarElemento = (e: ElementoPlantilla, elementos: ElementoPlantilla[]): ElementoPlantilla => ({
  ...e, id: nuevoId(elementos), x: Math.min(e.x + 4, HOJA.ancho - 5), y: Math.min(e.y + 4, HOJA.alto - 5),
});

export const redondear = (n: number, paso = 0.5) => Math.round(n / paso) * paso;
