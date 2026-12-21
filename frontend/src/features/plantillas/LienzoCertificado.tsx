import React, { useRef } from 'react';
import type { ElementoPlantilla } from '../../domain/types';
import { HOJA, INTERLINEA, PT_A_MM, familia, redondear, tamanoQueCabe } from './lienzo';

const COLOR_GUIA = '#94a3b8';

interface Props {
  elementos: ElementoPlantilla[];
  /** Valores de ejemplo de cada campo */
  valores: Record<string, string>;
  /** Píxeles por milímetro */
  escala: number;
  mostrarGuias?: boolean;
  editable?: boolean;
  seleccionado?: string | null;
  /** Nombre legible de cada campo, para los que no tienen valor de ejemplo */
  nombresCampo?: Record<string, string>;
  onSeleccionar?: (id: string | null) => void;
  /** Al empezar a mover o a cambiar el ancho (para deshacer) */
  onInicioCambio?: () => void;
  onCambiar?: (id: string, cambios: Partial<ElementoPlantilla>) => void;
}

type Arrastre = { id: string; modo: 'mover' | 'ancho'; px: number; py: number; x: number; y: number; ancho: number; movido: boolean };

/**
 * Hoja A4 con los elementos de una plantilla, a escala. Sirve de miniatura en la galería y de
 * lienzo del editor (arrastrar para mover; el tirador derecho cambia el ancho de la caja).
 * Misma geometría que el PDF: la `y` de un texto es el borde superior y el alto de línea es 1,2.
 */
export const LienzoCertificado: React.FC<Props> = ({
  elementos, valores, escala, mostrarGuias = true, editable = false, seleccionado, nombresCampo,
  onSeleccionar, onInicioCambio, onCambiar,
}) => {
  const arrastre = useRef<Arrastre | null>(null);

  const empezar = (ev: React.PointerEvent, e: ElementoPlantilla, modo: Arrastre['modo']) => {
    if (!editable) return;
    ev.stopPropagation();
    ev.preventDefault();
    onSeleccionar?.(e.id);
    let ancho = e.ancho;
    if (modo === 'ancho' && !ancho) {
      const caja = (ev.currentTarget.parentElement as HTMLElement | null)?.getBoundingClientRect();
      ancho = caja ? caja.width / escala : 40;
    }
    arrastre.current = { id: e.id, modo, px: ev.clientX, py: ev.clientY, x: e.x, y: e.y, ancho, movido: false };
    (ev.currentTarget as HTMLElement).setPointerCapture(ev.pointerId);
  };

  const mover = (ev: React.PointerEvent) => {
    const a = arrastre.current;
    if (!a) return;
    const dx = (ev.clientX - a.px) / escala;
    const dy = (ev.clientY - a.py) / escala;
    if (!a.movido) {
      if (Math.abs(dx) < 0.3 && Math.abs(dy) < 0.3) return;
      a.movido = true;
      onInicioCambio?.();
    }
    // Alt: sin imán de medio milímetro
    const paso = ev.altKey ? 0.1 : 0.5;
    if (a.modo === 'mover') {
      onCambiar?.(a.id, {
        x: Math.max(-10, Math.min(HOJA.ancho, redondear(a.x + dx, paso))),
        y: Math.max(-10, Math.min(HOJA.alto, redondear(a.y + dy, paso))),
      });
    } else {
      onCambiar?.(a.id, { ancho: Math.max(2, Math.min(HOJA.ancho, redondear(a.ancho + dx, paso))) });
    }
  };

  const soltar = () => {
    arrastre.current = null;
  };

  const tirador = (e: ElementoPlantilla) =>
    editable && seleccionado === e.id ? (
      <span
        onPointerDown={(ev) => empezar(ev, e, 'ancho')}
        onPointerMove={mover}
        onPointerUp={soltar}
        title="Arrastre para cambiar el ancho"
        className="absolute -right-1.5 top-1/2 -translate-y-1/2 w-3 h-3 rounded-sm bg-blue-600 border border-white cursor-ew-resize"
      />
    ) : null;

  const marco = (e: ElementoPlantilla) =>
    editable
      ? seleccionado === e.id
        ? 'outline outline-1 outline-blue-600 outline-offset-1 bg-blue-500/10'
        : 'hover:outline hover:outline-1 hover:outline-blue-300 hover:outline-offset-1'
      : '';

  return (
    <div
      className="relative bg-white shadow-md overflow-hidden select-none text-black"
      style={{ width: HOJA.ancho * escala, height: HOJA.alto * escala }}
      onPointerDown={() => editable && onSeleccionar?.(null)}
    >
      {elementos.map((e) => {
        const guia = !e.imprimir;
        if (guia && !mostrarGuias) return null;
        const color = guia ? COLOR_GUIA : '#000';
        const comunes = {
          onPointerDown: (ev: React.PointerEvent) => empezar(ev, e, 'mover'),
          onPointerMove: mover,
          onPointerUp: soltar,
        };

        if (e.tipo === 'linea') {
          const grosor = Math.max(1, (e.grosor || 0.5) * PT_A_MM * escala);
          return (
            <div key={e.id} {...comunes}
              className={`absolute ${editable ? 'cursor-move' : ''} ${marco(e)}`}
              style={{ left: e.x * escala, top: e.y * escala - 4, width: Math.max(2, e.ancho * escala), height: 8 }}>
              <div style={{ marginTop: 4 - grosor / 2, borderTop: `${grosor}px ${e.punteada ? 'dotted' : 'solid'} ${color}` }} />
              {tirador(e)}
            </div>
          );
        }

        const etiqueta = e.tipo === 'campo' ? (e.etiqueta || '').trim() : '';
        let valor = e.tipo === 'campo' ? valores[e.campo || ''] || '' : e.texto || '';
        const vacio = e.tipo === 'campo' && !valor;
        if (vacio && editable) valor = `[${nombresCampo?.[e.campo || ''] || e.campo}]`;
        const tam = e.tipo === 'campo' ? tamanoQueCabe(e, etiqueta, valor) : e.tamano || 11;
        const px = tam * PT_A_MM * escala;
        const caja = e.ancho > 0;
        const izquierda = (e.alineacion || 'izquierda') === 'izquierda';
        const alinear = { izquierda: 'left', centro: 'center', derecha: 'right' }[e.alineacion || 'izquierda'] as React.CSSProperties['textAlign'];
        const estiloValor: React.CSSProperties = {
          fontWeight: e.negrita ? 700 : 400,
          fontStyle: e.cursiva ? 'italic' : 'normal',
          color: vacio ? '#3b82f6' : undefined,
        };
        const spanEtiqueta = etiqueta ? (
          <span style={{ fontWeight: e.etiqueta_negrita !== false ? 700 : 400, whiteSpace: 'pre' }}>{`${etiqueta} `}</span>
        ) : null;

        return (
          <div key={e.id} {...comunes}
            className={`absolute ${editable ? 'cursor-move' : ''} ${marco(e)}`}
            style={{
              left: e.x * escala, top: e.y * escala, width: caja ? e.ancho * escala : undefined,
              fontFamily: familia(e.fuente), fontSize: px, lineHeight: INTERLINEA, color,
              whiteSpace: caja && !e.ajustar ? 'normal' : 'pre', textAlign: caja ? alinear : 'left',
              display: caja && izquierda && etiqueta ? 'flex' : 'block', overflowWrap: 'anywhere',
            }}>
            {spanEtiqueta}
            {caja && izquierda && etiqueta ? <span className="flex-1 min-w-0" style={estiloValor}>{valor}</span> : <span style={estiloValor}>{valor}</span>}
            {tirador(e)}
          </div>
        );
      })}
    </div>
  );
};
