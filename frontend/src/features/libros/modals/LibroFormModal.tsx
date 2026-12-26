import React, { useState } from 'react';
import type { Capilla, LibroSacramental } from '../../../domain/types';
import { Button } from '../../../components/common/Button';
import { SelectBuscador } from '../../../components/common/SelectBuscador';
import { nombrePropio, oracion } from '../../../utils/texto';
import { inputCls, labelCls } from '../../partidas/utils';
import { PAGINAS_BASE, PARTIDAS_POR_PAGINA_BASE, SACRAMENTOS, numero, sacramentoDe } from '../utils';

interface Props {
  libro: LibroSacramental | null;
  capillas: Capilla[];
  guardando: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (l: Partial<LibroSacramental>) => void;
}

export const LibroFormModal: React.FC<Props> = ({ libro, capillas, guardando, error, onClose, onSubmit }) => {
  const [d, setD] = useState({
    capilla: libro?.capilla ?? capillas[0]?.id ?? '',
    tipo_sacramento: libro?.tipo_sacramento ?? 'BAUTISMO' as LibroSacramental['tipo_sacramento'],
    numero_libro: libro?.numero_libro ?? '',
    fecha_apertura: libro?.fecha_apertura ?? new Date().toISOString().slice(0, 10),
    fecha_cierre: libro?.fecha_cierre ?? '',
    estado: libro?.estado ?? 'ABIERTO' as LibroSacramental['estado'],
    // Como texto, para poder borrar el número mientras se escribe
    paginas: String(libro?.paginas ?? PAGINAS_BASE),
    partidas_por_pagina: String(libro?.partidas_por_pagina ?? PARTIDAS_POR_PAGINA_BASE),
  });
  const campo = (k: keyof typeof d) => ({
    value: d[k],
    onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setD((x) => ({ ...x, [k]: e.target.value.toUpperCase() })),
    className: inputCls,
  });

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    const { capilla, tipo_sacramento, numero_libro, fecha_cierre, estado, ...resto } = d;
    const comunes = { ...resto, paginas: Number(d.paginas), partidas_por_pagina: Number(d.partidas_por_pagina) };
    onSubmit(libro
      ? { ...comunes, id: libro.id, estado, fecha_cierre: fecha_cierre || undefined }
      : { ...comunes, capilla, tipo_sacramento, numero_libro });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <form onSubmit={enviar} role="dialog" aria-modal="true" aria-labelledby="titulo-libro"
        className="relative w-full max-w-2xl max-h-full overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 space-y-4 text-base">
        <div>
          <h2 id="titulo-libro" className="font-titulo text-2xl font-extrabold text-texto dark:text-slate-100">
            {libro ? `Editar libro ${libro.numero_libro} de ${sacramentoDe(libro.tipo_sacramento).nombre}` : 'Nuevo libro'}
          </h2>
          {libro && <p className="text-gris dark:text-slate-400">{nombrePropio(libro.capilla_nombre)}</p>}
        </div>
        {error && <p role="alert" className="p-3 rounded-lg bg-anulada-suave dark:bg-rose-950/40 text-anulada dark:text-rose-300">{error}</p>}
        {!libro && (
          <div className="grid sm:grid-cols-3 gap-3">
            <label><span className={labelCls}>Capilla *</span>
              <SelectBuscador required value={d.capilla} onChange={(v) => setD((x) => ({ ...x, capilla: v }))} className={inputCls} opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
            </label>
            <label><span className={labelCls}>Sacramento *</span>
              <select {...campo('tipo_sacramento')}>{SACRAMENTOS.map((s) => <option key={s.clave} value={s.clave}>{oracion(s.nombre.toUpperCase())}</option>)}</select>
            </label>
            <label><span className={labelCls}>Número de libro *</span><input required maxLength={50} {...campo('numero_libro')} /></label>
          </div>
        )}
        <div className="grid sm:grid-cols-2 gap-3">
          <label><span className={labelCls}>Páginas del libro *</span><input type="number" inputMode="numeric" required min={1} max={2000} {...campo('paginas')} /></label>
          <label><span className={labelCls}>Partidas por página *</span><input type="number" inputMode="numeric" required min={1} max={100} {...campo('partidas_por_pagina')} /></label>
          <p className="sm:col-span-2 text-gris dark:text-slate-400">En este libro entran {numero(Number(d.paginas) * Number(d.partidas_por_pagina))} partidas.</p>
        </div>
        <div className="grid sm:grid-cols-3 gap-3">
          <label><span className={labelCls}>Fecha de apertura *</span><input type="date" required {...campo('fecha_apertura')} /></label>
          {libro && (
            <>
              <label><span className={labelCls}>Fecha de cierre</span><input type="date" {...campo('fecha_cierre')} /></label>
              <label><span className={labelCls}>Estado</span>
                <select {...campo('estado')}>
                  <option value="ABIERTO">Abierto</option><option value="CERRADO">Cerrado</option><option value="ARCHIVADO">Archivado</option>
                </select>
              </label>
            </>
          )}
        </div>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>Cancelar</Button>
          <Button type="submit" disabled={guardando}>{guardando ? 'Guardando…' : 'Guardar'}</Button>
        </div>
      </form>
    </div>
  );
};
