import React, { useState } from 'react';
import { ArrowDown, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight } from 'lucide-react';
import { oracion } from '../../utils/texto';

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
        className={`inline-flex items-center gap-0.5 min-h-7 px-1.5 rounded-md transition-colors cursor-pointer ${
          activo ? 'bg-azul text-white' : 'text-gris dark:text-slate-400 hover:bg-cielo dark:hover:bg-slate-700'
        }`}
      >
        {label && <span>{oracion(label)}</span>}
        <Icono className="w-3.5 h-3.5" />
        {activo && (sp?.orden?.length ?? 0) > 1 && <span>{idx + 1}</span>}
      </button>
    );
  };

  return (
    <div className="p-4 sm:p-5 rounded-xl bg-white dark:bg-slate-900 space-y-3">
      {title && (
        <div className="flex items-center justify-between">
          <h2 className="font-titulo text-[26px] leading-tight font-extrabold text-texto dark:text-slate-100">
            {oracion(title)}
          </h2>
          <span className="text-sm text-gris dark:text-slate-400">
            {totalItems} {totalItems === 1 ? 'registro' : 'registros'}
          </span>
        </div>
      )}

      {loading ? (
        <div role="status" className="space-y-2 pt-1 animate-pulse motion-reduce:animate-none">
          <span className="sr-only">Cargando registros</span>
          {Array.from({ length: 6 }, (_, i) => (
            <div key={i} className="h-12 rounded-md bg-cielo dark:bg-slate-800" />
          ))}
        </div>
      ) : totalItems === 0 ? (
        <div className="p-8 text-center text-gris dark:text-slate-400 text-base">
          {oracion(emptyMessage)}
        </div>
      ) : (
        <div className="space-y-4">
          <div className="relative overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-gris dark:text-slate-400 border-b border-linea dark:border-slate-700">
                <tr>
                  {columns.map((col, index) => (
                    <th
                      key={index}
                      scope="col"
                      className={`py-2.5 px-3 font-semibold ${col.className || ''}`}
                    >
                      {col.sort && sp?.onOrdenar ? (
                        <div className={`flex items-center gap-x-1 whitespace-nowrap ${col.sort.length > 1 ? 'flex-wrap' : ''} ${col.className?.includes('text-center') ? 'justify-center' : ''}`}>
                          <span className={col.sort.length > 1 ? 'w-full' : ''}>{oracion(col.header)}</span>
                          {col.sort.map(botonOrden)}
                        </div>
                      ) : (
                        oracion(col.header)
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-cielo dark:divide-slate-800 font-medium text-texto dark:text-slate-200">
                {paginatedData.map((item, rowIdx) => (
                  <tr
                    key={rowIdx}
                    className="hover:bg-bruma dark:hover:bg-slate-800/40 transition-colors"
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
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 text-sm text-gris dark:text-slate-400">
            <div>
              {totalItems > 0 ? (
                <span>
                  {startIndex + 1} a {endIndex} de {totalItems}
                </span>
              ) : (
                <span>Sin registros</span>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-center gap-3">
              {/* Rows Per Page Select */}
              <label className="flex items-center gap-2">
                <span>Mostrar</span>
                <select
                  value={pageSize}
                  onChange={(e) => {
                    setPageSize(Number(e.target.value));
                    setCurrentPage(1);
                  }}
                  className="h-11 px-2 rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-texto dark:text-slate-200 text-sm"
                >
                  <option value={20}>20</option>
                  <option value={50}>50</option>
                  <option value={100}>100</option>
                  {/* ponytail: el backend limita page_size a 100, sin TODOS en modo servidor */}
                  {!sp && <option value={totalItems}>Todos</option>}
                </select>
              </label>

              {/* Prev/Next buttons */}
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  disabled={activePage === 1 || loading}
                  aria-label="Página anterior"
                  onClick={() => setCurrentPage(activePage - 1)}
                  className="w-11 h-11 grid place-items-center rounded-lg text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 disabled:opacity-40 disabled:cursor-not-allowed transition-colors cursor-pointer"
                >
                  <ChevronLeft className="w-5 h-5" />
                </button>
                <span className="px-2">
                  Página {activePage} de {totalPages}
                </span>
                <button
                  type="button"
                  disabled={activePage === totalPages || loading}
                  aria-label="Página siguiente"
                  onClick={() => setCurrentPage(activePage + 1)}
                  className="w-11 h-11 grid place-items-center rounded-lg text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 disabled:opacity-40 disabled:cursor-not-allowed transition-colors cursor-pointer"
                >
                  <ChevronRight className="w-5 h-5" />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
