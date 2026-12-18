import React, { useEffect, useRef, useState } from 'react';
import type { HorarioAtencion } from '../../../domain/types';
import { DIAS, estiloTipo, mismoDia } from '../../eventos/calendario';
import { ESTILO_CELDA, MIN_CELDA, corto, diasSemana, hhmm, inicioCelda, piezaDeCelda } from '../horarios';
import type { Pieza } from '../horarios';

interface Props {
  lunes: Date;
  horas: [number, number];
  piezas: Pieza[];
  franjas: HorarioAtencion[];
  puedeEditar: boolean;
  onPieza: (p: Pieza) => void;
  /** Clic en la franja de un día concreto: cancelar solo ese día (la grilla permanente se edita aparte) */
  onFranja: (f: HorarioAtencion, dia: Date) => void;
  onSeleccion: (inicio: Date, fin: Date, conflictos: Pieza[]) => void;
}

const ABRE_DETALLE: Pieza['clase'][] = ['bloqueo', 'misa', 'evento'];

/**
 * Calendario semanal en celdas de 30 minutos. Clic sobre una misa, un evento o un bloqueo lo abre;
 * clic o arrastre sobre celdas libres, de descanso o fuera de atención crea una franja, misa o bloqueo.
 */
export const SemanaHorarios: React.FC<Props> = ({ lunes, horas, piezas, franjas, puedeEditar, onPieza, onFranja, onSeleccion }) => {
  const dias = diasSemana(lunes);
  const celdas = ((horas[1] - horas[0]) * 60) / MIN_CELDA;
  const hoy = new Date();
  const [sel, setSel] = useState<{ dia: number; a: number; b: number } | null>(null);
  const arrastrando = useRef(false);

  // Pieza de cada celda, por día
  const mapa = dias.map((d) => Array.from({ length: celdas }, (_, n) => piezaDeCelda(piezas, inicioCelda(d, horas[0], n))));

  const rangoSel = sel ? [Math.min(sel.a, sel.b), Math.max(sel.a, sel.b)] : null;
  const conflictosSel = sel && rangoSel
    ? [...new Set(mapa[sel.dia].slice(rangoSel[0], rangoSel[1] + 1).filter((p): p is Pieza => !!p && ABRE_DETALLE.includes(p.clase)))]
    : [];

  // Soltar fuera del calendario cancela la selección
  useEffect(() => {
    const cancelar = () => { arrastrando.current = false; setSel(null); };
    window.addEventListener('mouseup', cancelar);
    return () => window.removeEventListener('mouseup', cancelar);
  }, []);

  const terminar = () => {
    if (!arrastrando.current || !sel || !rangoSel) return;
    onSeleccion(inicioCelda(dias[sel.dia], horas[0], rangoSel[0]), inicioCelda(dias[sel.dia], horas[0], rangoSel[1] + 1), conflictosSel);
  };

  const bajar = (dia: number, n: number, p: Pieza | null) => {
    if (p && ABRE_DETALLE.includes(p.clase)) { onPieza(p); return; }
    if (!puedeEditar) return;
    arrastrando.current = true;
    setSel({ dia, a: n, b: n });
  };

  return (
    <div className="rounded-2xl overflow-hidden border border-blue-100 dark:border-slate-800 bg-white dark:bg-slate-900 select-none">
      <div className="max-h-[70vh] overflow-auto" onMouseUp={terminar}>
        <div className="grid grid-cols-[3.5rem_repeat(7,minmax(7rem,1fr))] min-w-[56rem]">
          {/* Cabecera: día y franjas configuradas (clic para editar) */}
          <div className="sticky top-0 z-10 bg-blue-50 dark:bg-slate-800" />
          {dias.map((d, i) => {
            const delDia = franjas.filter((f) => f.dia_semana === i).sort((a, b) => a.hora_inicio.localeCompare(b.hora_inicio));
            return (
              <div key={i} className={`sticky top-0 z-10 p-1.5 border-l border-blue-100 dark:border-slate-700 space-y-1 ${mismoDia(d, hoy) ? 'bg-blue-100 dark:bg-slate-700' : 'bg-blue-50 dark:bg-slate-800'}`}>
                <p className="text-center text-[10px] font-black text-slate-500 dark:text-slate-400 tracking-wider">
                  {DIAS[i]} <span className="text-slate-900 dark:text-slate-100 text-sm">{d.getDate()}</span>
                </p>
                <div className="flex flex-wrap gap-1 justify-center">
                  {delDia.map((f) => (
                    <button key={f.id} type="button" onClick={() => onFranja(f, d)} title={puedeEditar ? 'Cancelar solo este día' : undefined}
                      className={`px-1.5 py-0.5 rounded-md border text-[9px] font-black font-mono cursor-pointer ${f.estado === 'INACTIVO' ? 'opacity-40 line-through' : ''} ${f.clase === 'ATENCION' ? 'border-emerald-300 text-emerald-700 dark:text-emerald-300' : 'border-amber-300 text-amber-700 dark:text-amber-300'}`}>
                      {f.clase === 'ATENCION' ? 'A' : 'D'} {corto(f.hora_inicio)}–{corto(f.hora_fin)}
                    </button>
                  ))}
                </div>
              </div>
            );
          })}

          {Array.from({ length: celdas }, (_, n) => (
            <React.Fragment key={n}>
              <div className="h-6 pr-1.5 text-right text-[10px] font-bold font-mono text-slate-400 border-t border-blue-50 dark:border-slate-800">
                {n % 2 === 0 ? hhmm(inicioCelda(lunes, horas[0], n)) : ''}
              </div>
              {dias.map((_, i) => {
                const p = mapa[i][n];
                const inicioRun = p && (n === 0 || mapa[i][n - 1] !== p);
                const seleccionada = sel?.dia === i && rangoSel && n >= rangoSel[0] && n <= rangoSel[1];
                const estilo = p ? (p.clase === 'evento' ? estiloTipo(p.codigo).chip : ESTILO_CELDA[p.clase]) : ESTILO_CELDA.fuera;
                return (
                  <div
                    key={i}
                    onMouseDown={() => bajar(i, n, p)}
                    onMouseEnter={() => { if (arrastrando.current && sel?.dia === i) setSel({ ...sel, b: n }); }}
                    title={p ? `${hhmm(p.inicio)}–${hhmm(p.fin)} · ${p.etiqueta}` : 'FUERA DE ATENCIÓN'}
                    className={`h-6 px-1 border-t border-l border-blue-50 dark:border-slate-800 text-[10px] font-black truncate leading-6 ${estilo} ${
                      seleccionada ? (conflictosSel.length ? 'bg-none! bg-rose-200! dark:bg-rose-900/70!' : 'bg-none! bg-blue-200! dark:bg-blue-900/70!') : ''
                    } ${p && ABRE_DETALLE.includes(p.clase) ? 'cursor-pointer hover:brightness-95' : puedeEditar ? 'cursor-crosshair hover:ring-1 hover:ring-inset hover:ring-blue-400' : ''}`}
                  >
                    {inicioRun && p.clase !== 'libre' && p.clase !== 'descanso' ? p.etiqueta : inicioRun ? <span className="opacity-70">{p.etiqueta}</span> : ''}
                  </div>
                );
              })}
            </React.Fragment>
          ))}
        </div>
      </div>
    </div>
  );
};
