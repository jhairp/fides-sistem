import { useState } from 'react';

/** Columnas por las que se ordena, en orden de prioridad (la primera manda). */
export type Orden = { clave: string; desc: boolean }[];

/**
 * Estado de paginación y orden en servidor para FeatureTable (prop `serverPagination`).
 * `alCambiar` se llama al cambiar de página, tamaño u orden (p. ej. para encender el indicador de carga).
 */
export function usePaginacionServidor(tamanoInicial = 20, alCambiar?: () => void) {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(tamanoInicial);
  const [totalItems, setTotalItems] = useState(0);
  const [orden, setOrden] = useState<Orden>([]);

  // ?orden=libro,-folio: el backend ordena por varias columnas a la vez
  const ordenParam = orden.map((o) => (o.desc ? '-' : '') + o.clave).join(',');

  return {
    params: { page, page_size: pageSize, ...(ordenParam ? { orden: ordenParam } : {}) },
    ordenParam,
    setTotalItems,
    /** Volver a la página 1 (al cambiar filtros o búsqueda). */
    irAPrimera: () => setPage(1),
    tabla: {
      page,
      pageSize,
      totalItems,
      orden,
      onPageChange: (p: number) => {
        alCambiar?.();
        setPage(p);
      },
      onPageSizeChange: (size: number) => {
        alCambiar?.();
        setPageSize(size);
        setPage(1);
      },
      /** Ascendente -> descendente -> sin orden. Las demás columnas ordenadas se conservan. */
      onOrdenar: (clave: string) => {
        alCambiar?.();
        setOrden((actual) => {
          const o = actual.find((x) => x.clave === clave);
          if (!o) return [...actual, { clave, desc: false }];
          if (!o.desc) return actual.map((x) => (x.clave === clave ? { clave, desc: true } : x));
          return actual.filter((x) => x.clave !== clave);
        });
        setPage(1);
      },
    },
  };
}
