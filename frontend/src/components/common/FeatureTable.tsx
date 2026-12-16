import React, { useState } from 'react';
import { ArrowDown, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight, RefreshCw } from 'lucide-react';

export interface TableColumn<T> {
  header: string;
  render?: (item: T, index: number) => React.ReactNode;
  className?: string;
  /** Botones de orden en la cabecera (solo con serverPagination). Varios = sub-columnas, p. ej. libro/folio/partida. */
  sort?: { key: string; label?: string }[];
}

interface FeatureTableProps<T> {
  columns: TableColumn<T>[];
  data: T[];
  loading: boolean;
  emptyMessage: string;
  defaultPageSize?: number;
  title?: string;
  /** Paginación en servidor: `data` ya es la página actual y el total viene de la API. */
  serverPagination?: {
    page: number;
    pageSize: number;
    totalItems: number;
    onPageChange: (page: number) => void;
    onPageSizeChange: (size: number) => void;
    orden?: { clave: string; desc: boolean }[];
    onOrdenar?: (clave: string) => void;
  };
}

export function FeatureTable<T>({
  columns,
  data,
  loading,
  emptyMessage,
  defaultPageSize = 20,
  title,
  serverPagination: sp,
}: FeatureTableProps<T>) {
  const [localPage, setLocalPage] = useState(1);
  const [localPageSize, setLocalPageSize] = useState(defaultPageSize);

  const pageSize = sp ? sp.pageSize : localPageSize;
  const totalItems = sp ? sp.totalItems : data.length;
  const totalPages = Math.ceil(totalItems / pageSize) || 1;

  // Sync page if out of bounds (e.g., after filter)
  const activePage = Math.min(sp ? sp.page : localPage, totalPages);
  const setCurrentPage = sp ? sp.onPageChange : setLocalPage;
  const setPageSize = sp ? sp.onPageSizeChange : setLocalPageSize;

  // Pagination slice (en modo servidor la API ya entrega solo la página)
  const startIndex = (activePage - 1) * pageSize;
  const endIndex = Math.min(startIndex + (sp ? data.length : pageSize), totalItems);
  const paginatedData = sp ? data : data.slice(startIndex, endIndex);

  // Botón de orden: muestra la dirección y, si hay varias columnas ordenadas, su prioridad
  const botonOrden = ({ key, label }: { key: string; label?: string }) => {
    const idx = sp?.orden?.findIndex((o) => o.clave === key) ?? -1;
    const activo = idx >= 0 ? sp!.orden![idx] : null;
    const Icono = !activo ? ArrowUpDown : activo.desc ? ArrowDown : ArrowUp;
    return (
      <button
        key={key}
        type="button"
        onClick={() => sp?.onOrdenar?.(key)}
        title={`Ordenar${label ? ` por ${label}` : ''}: ${!activo ? 'ascendente' : !activo.desc ? 'descendente' : 'quitar orden'}`}
        className={`inline-flex items-center gap-0.5 px-1 py-0.5 rounded-md transition-colors cursor-pointer ${
          activo ? 'bg-blue-600 text-white' : 'text-blue-900/50 dark:text-slate-500 hover:bg-blue-100 dark:hover:bg-slate-700'
        }`}
      >
        {label && <span className="text-[9px]">{label}</span>}
        <Icono className="w-3 h-3" />
        {activo && (sp?.orden?.length ?? 0) > 1 && <span className="text-[9px]">{idx + 1}</span>}
      </button>
    );
  };

  return (
    <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-sm space-y-3">
      {title && (
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider">
            {title}
          </h3>
          <span className="text-[10px] font-semibold text-slate-400 dark:text-slate-500 bg-slate-50 dark:bg-slate-800 px-2 py-0.5 rounded-lg border border-slate-100 dark:border-slate-800">
            TOTAL: {totalItems} REGISTROS
          </span>
        </div>
      )}

      {loading ? (
        <div className="p-8 text-center text-slate-500 dark:text-slate-400 text-xs font-semibold animate-pulse flex items-center justify-center gap-2">
          <RefreshCw className="w-3.5 h-3.5 animate-spin text-blue-600" />
          CARGANDO EXPEDIENTES...
        </div>
      ) : totalItems === 0 ? (
        <div className="p-8 text-center text-slate-500 dark:text-slate-400 text-xs font-normal">
          {emptyMessage}
        </div>
      ) : (
        <div className="space-y-4">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-blue-50/70 dark:bg-slate-800/80 text-blue-900 dark:text-slate-300 font-semibold uppercase tracking-wider">
                <tr>
                  {columns.map((col, index) => (
                    <th
                      key={index}
                      className={`py-2.5 px-3 ${col.className || ''} ${
                        index === 0
                          ? 'rounded-l-xl'
                          : index === columns.length - 1
                          ? 'rounded-r-xl'
                          : ''
                      }`}
                    >
                      {col.sort && sp?.onOrdenar ? (
                        <div className={`flex items-center gap-1 flex-wrap ${col.className?.includes('text-center') ? 'justify-center' : ''}`}>
                          <span>{col.header}</span>
                          {col.sort.map(botonOrden)}
                        </div>
                      ) : (
                        col.header
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-blue-50 dark:divide-slate-800 font-medium text-slate-800 dark:text-slate-200 uppercase">
                {paginatedData.map((item, rowIdx) => (
                  <tr
                    key={rowIdx}
                    className="hover:bg-blue-50/40 dark:hover:bg-slate-800/40 transition-colors"
                  >
                    {columns.map((col, colIdx) => (
                      <td key={colIdx} className={`py-2.5 px-3 ${col.className || ''}`}>
                        {col.render ? col.render(item, startIndex + rowIdx) : (item as any)[col.header]}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination Controls */}
          <div className="pt-2 border-t border-slate-100 dark:border-slate-800 flex flex-col sm:flex-row items-center justify-between gap-3 text-[11px] font-semibold text-slate-500 dark:text-slate-400">
            <div>
              {totalItems > 0 ? (
                <span>
                  MOSTRANDO {startIndex + 1}-{endIndex} DE {totalItems} REGISTROS
                </span>
              ) : (
                <span>0 REGISTROS</span>
              )}
            </div>

            <div className="flex items-center gap-3">
              {/* Rows Per Page Select */}
              <div className="flex items-center gap-1.5">
                <span>MOSTRAR:</span>
                <select
                  value={pageSize}
                  onChange={(e) => {
                    setPageSize(Number(e.target.value));
                    setCurrentPage(1);
                  }}
                  className="p-1 rounded bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 outline-none text-[10px]"
                >
                  <option value={20}>20</option>
                  <option value={50}>50</option>
                  <option value={100}>100</option>
                  {/* ponytail: el backend limita page_size a 100, sin TODOS en modo servidor */}
                  {!sp && <option value={totalItems}>TODOS</option>}
                </select>
              </div>

              {/* Prev/Next buttons */}
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  disabled={activePage === 1 || loading}
                  onClick={() => setCurrentPage(activePage - 1)}
                  className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 disabled:opacity-50 disabled:cursor-not-allowed transition-colors cursor-pointer"
                >
                  <ChevronLeft className="w-3.5 h-3.5" />
                </button>
                <span className="px-2">
                  PÁG. {activePage} DE {totalPages}
                </span>
                <button
                  type="button"
                  disabled={activePage === totalPages || loading}
                  onClick={() => setCurrentPage(activePage + 1)}
                  className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 disabled:opacity-50 disabled:cursor-not-allowed transition-colors cursor-pointer"
                >
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
