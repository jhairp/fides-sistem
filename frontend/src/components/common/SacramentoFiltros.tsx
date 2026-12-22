import React, { useState } from 'react';
import { ChevronDown, Loader2, Search, SlidersHorizontal, X } from 'lucide-react';
import { oracion } from '../../utils/texto';
import { filtrosVacios, type FiltrosSacramento } from '../../domain/filtrosSacramento';

interface Props {
  loading: boolean;
  onBuscar: (filtros: FiltrosSacramento) => void;
  mostrarTipo?: boolean;
  mostrarPadres?: boolean;
  titularLabel?: string;
}

const inputBase =
  'w-full h-[46px] rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-texto dark:text-slate-100 placeholder-slate-400 text-base font-medium';
const inputCls = `${inputBase} px-3`;
const fechaCls = `${inputBase} px-3 cursor-pointer`;
const etiquetaCls = 'text-sm font-medium text-texto dark:text-slate-300 block mb-1.5';
const seccionCls = 'font-titulo text-xl font-extrabold text-texto dark:text-slate-100 mb-2';
const btnSecundario =
  'min-h-[46px] px-4 inline-flex items-center gap-2 rounded-lg bg-white dark:bg-slate-800 border border-linea dark:border-slate-700 text-texto dark:text-slate-100 text-base font-semibold hover:bg-cielo dark:hover:bg-slate-700 transition-colors cursor-pointer';

export const SacramentoFiltros: React.FC<Props> = ({
  loading,
  onBuscar,
  mostrarTipo = false,
  mostrarPadres = true,
  titularLabel = 'Datos del titular',
}) => {
  const [f, setF] = useState<FiltrosSacramento>(filtrosVacios);
  const [verFiltros, setVerFiltros] = useState(false);
  const hayFiltros = Object.values(f).some(Boolean);
  // Filtros que están ocultos y tienen valor: se indican en el botón para no olvidarlos
  const ocultosActivos = (Object.keys(f) as (keyof FiltrosSacramento)[])
    .filter((k) => !['nombres', 'apellido_paterno', 'apellido_materno'].includes(k) && f[k]).length;

  const campo = (clave: keyof FiltrosSacramento, etiqueta: string, tipo: 'text' | 'date' = 'text') => (
    <label className="block min-w-0">
      <span className={etiquetaCls}>{etiqueta}</span>
      <input
        type={tipo}
        value={f[clave]}
        onChange={(e) => setF({ ...f, [clave]: tipo === 'text' ? e.target.value.toUpperCase() : e.target.value })}
        onKeyDown={(e) => e.key === 'Enter' && onBuscar(f)}
        className={tipo === 'text' ? inputCls : fechaCls}
      />
    </label>
  );

  return (
    <div role="search" aria-label={oracion(titularLabel.replace(/:$/, ''))} className="space-y-4">
      <div className="flex flex-col xl:flex-row xl:items-end gap-3">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 flex-1 min-w-0">
          {campo('nombres', 'Nombres')}
          {campo('apellido_paterno', 'Apellido paterno')}
          {campo('apellido_materno', 'Apellido materno')}
        </div>
        <div className="flex flex-wrap gap-2 shrink-0">
          <button
            type="button"
            onClick={() => onBuscar(f)}
            disabled={loading}
            className="min-h-[46px] min-w-32 px-5 inline-flex items-center justify-center gap-2 rounded-lg bg-azul hover:bg-azul-fuerte text-white text-base font-semibold transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Search className="w-5 h-5" />}
            Buscar
          </button>
          <button type="button" onClick={() => setVerFiltros((v) => !v)} aria-expanded={verFiltros} className={btnSecundario}>
            <SlidersHorizontal className="w-5 h-5" />
            Filtros
            {!verFiltros && ocultosActivos > 0 && (
              <span className="min-w-6 px-1.5 rounded-md bg-azul text-white text-sm text-center">{ocultosActivos}</span>
            )}
            <ChevronDown className={`w-4 h-4 transition-transform ${verFiltros ? 'rotate-180' : ''}`} />
          </button>
          {hayFiltros && (
            <button
              type="button"
              onClick={() => {
                setF(filtrosVacios);
                onBuscar(filtrosVacios);
              }}
              className={btnSecundario}
            >
              <X className="w-5 h-5" />
              Limpiar
            </button>
          )}
        </div>
      </div>

      {verFiltros && (
        <div className="p-4 sm:p-5 rounded-xl bg-white dark:bg-slate-900 grid grid-cols-1 lg:grid-cols-2 gap-x-8 gap-y-6">
          {mostrarTipo && (
            <label className="block min-w-0 lg:col-span-2 lg:max-w-sm">
              <span className={etiquetaCls}>Sacramento</span>
              <select
                value={f.tipo_sacramento}
                onChange={(e) => setF({ ...f, tipo_sacramento: e.target.value })}
                className={`${inputCls} cursor-pointer`}
              >
                <option value="">Todos los sacramentos</option>
                <option value="BAUTISMO">Bautismo</option>
                <option value="MATRIMONIO">Matrimonio</option>
                <option value="CONFIRMACION">Confirmación</option>
                <option value="COMUNION">Primera comunión</option>
              </select>
            </label>
          )}

          <fieldset className="min-w-0">
            <legend className={seccionCls}>Lugar en el libro</legend>
            <div className="grid grid-cols-3 gap-3">
              {campo('libro', 'Libro')}
              {campo('folio', 'Folio')}
              {campo('partida', 'Partida')}
            </div>
          </fieldset>

          {mostrarPadres && (
            <fieldset className="min-w-0">
              <legend className={seccionCls}>Padres{mostrarTipo ? ' (solo actas de bautismo)' : ''}</legend>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {campo('padre', 'Nombre del padre')}
                {campo('madre', 'Nombre de la madre')}
              </div>
            </fieldset>
          )}

          <fieldset className="min-w-0">
            <legend className={seccionCls}>Fecha de nacimiento</legend>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {campo('fecha_nac_desde', 'Desde', 'date')}
              {campo('fecha_nac_hasta', 'Hasta', 'date')}
            </div>
          </fieldset>

          <fieldset className="min-w-0">
            <legend className={seccionCls}>Fecha del sacramento</legend>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {campo('fecha_desde', 'Desde', 'date')}
              {campo('fecha_hasta', 'Hasta', 'date')}
            </div>
          </fieldset>
        </div>
      )}
    </div>
  );
};
