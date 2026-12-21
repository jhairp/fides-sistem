import React, { useState } from 'react';
import { BookOpen, Bookmark, Cake, Calendar, ChevronDown, FileText, Hash, Loader2, Search, SlidersHorizontal, User, Users, X } from 'lucide-react';
import { filtrosVacios, type FiltrosSacramento } from '../../domain/filtrosSacramento';

interface Props {
  loading: boolean;
  onBuscar: (filtros: FiltrosSacramento) => void;
  mostrarTipo?: boolean;
  mostrarPadres?: boolean;
  titularLabel?: string;
}

const inputBase =
  'w-full py-2 rounded-xl bg-blue-50/50 dark:bg-slate-800 border border-blue-100 dark:border-slate-700 text-slate-900 dark:text-slate-100 placeholder-slate-400 text-xs font-semibold uppercase focus:outline-none focus:ring-2 focus:ring-blue-600';
const inputCls = `${inputBase} px-3`;
const fechaCls =
  'w-full px-2.5 py-1.5 rounded-xl bg-blue-50/50 dark:bg-slate-800 border border-blue-100 dark:border-slate-700 text-slate-900 dark:text-slate-100 text-xs font-semibold outline-none focus:ring-2 focus:ring-blue-600 cursor-pointer';
const etiquetaCls = 'text-[9px] font-bold text-slate-400 uppercase block mb-1';
const seccionCls = 'text-[11px] font-bold text-slate-600 dark:text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5';

export const SacramentoFiltros: React.FC<Props> = ({
  loading,
  onBuscar,
  mostrarTipo = false,
  mostrarPadres = true,
  titularLabel = 'DATOS DEL TITULAR (FELIGRÉS / CONTRAYENTES):',
}) => {
  const [f, setF] = useState<FiltrosSacramento>(filtrosVacios);
  const [verFiltros, setVerFiltros] = useState(false);
  const hayFiltros = Object.values(f).some(Boolean);
  // Filtros que están ocultos y tienen valor: se indican en el botón para no olvidarlos
  const ocultosActivos = (Object.keys(f) as (keyof FiltrosSacramento)[])
    .filter((k) => !['nombres', 'apellido_paterno', 'apellido_materno'].includes(k) && f[k]).length;

  const texto = (campo: keyof FiltrosSacramento, etiqueta: string, placeholder: string) => (
    <div>
      <span className={etiquetaCls}>{etiqueta}</span>
      <input
        type="text"
        value={f[campo]}
        onChange={(e) => setF({ ...f, [campo]: e.target.value.toUpperCase() })}
        onKeyDown={(e) => e.key === 'Enter' && onBuscar(f)}
        placeholder={placeholder}
        className={inputCls}
      />
    </div>
  );

  const ubicacion = (campo: keyof FiltrosSacramento, etiqueta: string, placeholder: string, Icono: typeof Bookmark, color: string) => (
    <div>
      <span className={etiquetaCls}>{etiqueta}</span>
      <div className="relative">
        <Icono className={`w-4 h-4 absolute left-3.5 top-3 ${color}`} />
        <input
          type="text"
          value={f[campo]}
          onChange={(e) => setF({ ...f, [campo]: e.target.value.toUpperCase() })}
          onKeyDown={(e) => e.key === 'Enter' && onBuscar(f)}
          placeholder={placeholder}
          className={`${inputBase} pl-10 pr-3`}
        />
      </div>
    </div>
  );

  const rango = (desde: keyof FiltrosSacramento, hasta: keyof FiltrosSacramento) => (
    <div className="grid grid-cols-2 gap-2">
      {[[desde, 'DESDE:'], [hasta, 'HASTA:']].map(([campo, etiqueta]) => (
        <div key={campo}>
          <span className={etiquetaCls}>{etiqueta}</span>
          <input
            type="date"
            value={f[campo as keyof FiltrosSacramento]}
            onChange={(e) => setF({ ...f, [campo]: e.target.value })}
            onKeyDown={(e) => e.key === 'Enter' && onBuscar(f)}
            className={fechaCls}
          />
        </div>
      ))}
    </div>
  );

  return (
    <div className="p-4 sm:p-5 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-sm space-y-4">
      <div>
        <p className={seccionCls}>
          <User className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
          <span>{titularLabel}</span>
        </p>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {texto('nombres', 'NOMBRES:', 'EJ. EVA MARIA')}
          {texto('apellido_paterno', 'APELLIDO PATERNO:', 'EJ. FLORES')}
          {texto('apellido_materno', 'APELLIDO MATERNO:', 'EJ. MAMANI')}
        </div>
      </div>

      {verFiltros && mostrarTipo && (
        <div className="pt-2 border-t border-slate-100 dark:border-slate-800">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {mostrarTipo && (
            <div>
              <span className={etiquetaCls}>SACRAMENTO:</span>
              <select
                value={f.tipo_sacramento}
                onChange={(e) => setF({ ...f, tipo_sacramento: e.target.value })}
                className="w-full p-2 pr-8 rounded-xl bg-blue-50/50 dark:bg-slate-800 border border-blue-100 dark:border-slate-700 text-slate-900 dark:text-slate-100 text-xs font-semibold uppercase cursor-pointer outline-none focus:ring-2 focus:ring-blue-600"
              >
                <option value="">TODOS LOS SACRAMENTOS</option>
                <option value="BAUTISMO">BAUTISMO</option>
                <option value="MATRIMONIO">MATRIMONIO</option>
                <option value="CONFIRMACION">CONFIRMACIÓN</option>
                <option value="COMUNION">PRIMERA COMUNIÓN</option>
              </select>
            </div>
          )}
          </div>
        </div>
      )}

      {verFiltros && mostrarPadres && (
        <div className="pt-2 border-t border-slate-100 dark:border-slate-800">
          <p className={seccionCls}>
            <Users className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <span>NOMBRES DE LOS PADRES{mostrarTipo ? ' (FILTRO PARA ACTAS DE BAUTISMO)' : ''}:</span>
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {texto('padre', 'NOMBRE COMPLETO DEL PADRE:', 'EJ. CARLOS FLORES')}
            {texto('madre', 'NOMBRE COMPLETO DE LA MADRE:', 'EJ. MARIA MAMANI')}
          </div>
        </div>
      )}

      {verFiltros && (<>
      <div className="pt-2 border-t border-slate-100 dark:border-slate-800">
        <p className={seccionCls}>
          <BookOpen className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
          <span>UBICACIÓN FÍSICA EXACTA EN LIBROS (3 SECCIONES):</span>
        </p>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {ubicacion('libro', 'N° LIBRO (EXACTO):', 'EJ. 3', Bookmark, 'text-blue-600/70')}
          {ubicacion('folio', 'N° FOLIO / PÁGINA:', 'EJ. 118', FileText, 'text-amber-600/70')}
          {ubicacion('partida', 'N° PARTIDA:', 'EJ. 349', Hash, 'text-emerald-600/70')}
        </div>
      </div>

      <div className="pt-2 border-t border-slate-100 dark:border-slate-800 grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div>
          <span className="text-[11px] font-bold text-slate-600 dark:text-slate-300 uppercase flex items-center gap-1.5 mb-2">
            <Cake className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400" />
            RANGO DE FECHA DE NACIMIENTO:
          </span>
          {rango('fecha_nac_desde', 'fecha_nac_hasta')}
        </div>
        <div>
          <span className="text-[11px] font-bold text-slate-600 dark:text-slate-300 uppercase flex items-center gap-1.5 mb-2">
            <Calendar className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            RANGO DE FECHA DE CELEBRACIÓN (SACRAMENTO):
          </span>
          {rango('fecha_desde', 'fecha_hasta')}
        </div>
      </div>
      </>)}

      <div className="flex flex-wrap items-center justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
        <button
          type="button"
          onClick={() => setVerFiltros((v) => !v)}
          className="mr-auto inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 dark:bg-slate-800 dark:hover:bg-slate-700 dark:text-slate-200 text-xs font-bold uppercase transition-all cursor-pointer border border-slate-200 dark:border-slate-700"
        >
          <SlidersHorizontal className="w-4 h-4" />
          <span>{verFiltros ? 'OCULTAR FILTROS' : 'VER FILTROS'}</span>
          {!verFiltros && ocultosActivos > 0 && (
            <span className="px-1.5 rounded-full bg-blue-600 text-white text-[10px]">{ocultosActivos}</span>
          )}
          <ChevronDown className={`w-3.5 h-3.5 transition-transform ${verFiltros ? 'rotate-180' : ''}`} />
        </button>
        {hayFiltros && (
          <button
            type="button"
            onClick={() => {
              setF(filtrosVacios);
              onBuscar(filtrosVacios);
            }}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-600 dark:bg-rose-950/40 dark:hover:bg-rose-900/60 dark:text-rose-300 text-xs font-bold uppercase transition-all shadow-xs cursor-pointer border border-rose-200 dark:border-rose-900/50"
          >
            <X className="w-4 h-4" />
            <span>LIMPIAR FILTROS</span>
          </button>
        )}
        <button
          type="button"
          onClick={() => onBuscar(f)}
          disabled={loading}
          className="inline-flex items-center gap-2 px-6 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold uppercase transition-all shadow-md hover:shadow-lg cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
          <span>BUSCAR</span>
        </button>
      </div>
    </div>
  );
};
