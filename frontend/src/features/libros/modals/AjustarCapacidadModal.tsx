import React, { useState } from 'react';
import type { LibroSacramental, SugerenciaCapacidad } from '../../../domain/types';
import { Button } from '../../../components/common/Button';
import { nombrePropio } from '../../../utils/texto';
import { contar, sacramentoDe } from '../utils';

interface Props {
  propuestas: { libro: LibroSacramental; sugerencia: SugerenciaCapacidad }[];
  /** Cuántos van guardados, o null si aún no empezó. */
  avance: number | null;
  error: string;
  onClose: () => void;
  onSubmit: (s: SugerenciaCapacidad[]) => void;
}

/** Revisión en grupo de los libros cuyos registros indican otra capacidad que la guardada. */
export const AjustarCapacidadModal: React.FC<Props> = ({ propuestas, avance, error, onClose, onSubmit }) => {
  const [quitados, setQuitados] = useState<Set<string>>(new Set());
  const elegidos = propuestas.filter((p) => !quitados.has(p.libro.id));
  const alternar = (id: string) => setQuitados((q) => {
    const nuevo = new Set(q);
    if (!nuevo.delete(id)) nuevo.add(id);
    return nuevo;
  });
  const todos = elegidos.length === propuestas.length;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <div role="dialog" aria-modal="true" aria-labelledby="titulo-ajuste"
        className="w-full max-w-2xl max-h-full flex flex-col gap-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 text-base text-texto dark:text-slate-100">
        <div>
          <h2 id="titulo-ajuste" className="font-titulo text-2xl font-extrabold">Ajustar la capacidad de los libros</h2>
          <p className="text-gris dark:text-slate-400">Es lo que indican sus registros. Desmarque los libros que en realidad sean distintos.</p>
        </div>
        {error && <p role="alert" className="p-3 rounded-lg bg-anulada-suave dark:bg-rose-950/40 text-anulada dark:text-rose-300">{error}</p>}
        <label className="flex items-center gap-3 font-semibold cursor-pointer">
          <input type="checkbox" className="w-4 h-4 accent-azul" checked={todos} onChange={() => setQuitados(todos ? new Set(propuestas.map((p) => p.libro.id)) : new Set())} />
          Marcar todos
        </label>
        <ul className="min-h-0 flex-1 overflow-y-auto divide-y divide-linea dark:divide-slate-800 border-y border-linea dark:border-slate-800">
          {propuestas.map(({ libro, sugerencia }) => (
            <li key={libro.id}>
              <label className="py-2 flex items-center gap-3 cursor-pointer">
                <input type="checkbox" className="w-4 h-4 shrink-0 accent-azul" checked={!quitados.has(libro.id)} onChange={() => alternar(libro.id)} />
                <span className={`w-2 h-9 shrink-0 rounded-sm ${sacramentoDe(libro.tipo_sacramento).fondo}`} />
                <span className="min-w-0 flex-1">
                  <span className="block font-semibold">Libro {libro.numero_libro} de {sacramentoDe(libro.tipo_sacramento).nombre}</span>
                  <span className="block text-sm text-gris dark:text-slate-400 truncate">{nombrePropio(libro.capilla_nombre)}</span>
                </span>
                <span className="text-right text-sm">
                  {contar(sugerencia.paginas, 'página')}<br />de {contar(sugerencia.partidas_por_pagina, 'partida')}
                </span>
              </label>
            </li>
          ))}
        </ul>
        <div className="flex justify-end gap-2">
          <Button variant="secondary" disabled={avance !== null} onClick={onClose}>Cancelar</Button>
          <Button disabled={avance !== null || !elegidos.length} onClick={() => onSubmit(elegidos.map((p) => p.sugerencia))}>
            {avance !== null ? `Guardando ${avance} de ${elegidos.length}…` : `Ajustar ${contar(elegidos.length, 'libro')}`}
          </Button>
        </div>
      </div>
    </div>
  );
};
