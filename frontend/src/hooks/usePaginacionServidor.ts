import { useState } from 'react';

/**
 * Estado de paginación en servidor para FeatureTable (prop `serverPagination`).
 * `alCambiar` se llama al cambiar de página o tamaño (p. ej. para encender el indicador de carga).
 */
export function usePaginacionServidor(tamanoInicial = 20, alCambiar?: () => void) {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(tamanoInicial);
  const [totalItems, setTotalItems] = useState(0);

  return {
    params: { page, page_size: pageSize },
    setTotalItems,
    /** Volver a la página 1 (al cambiar filtros o búsqueda). */
    irAPrimera: () => setPage(1),
    tabla: {
      page,
      pageSize,
      totalItems,
      onPageChange: (p: number) => {
        alCambiar?.();
        setPage(p);
      },
      onPageSizeChange: (size: number) => {
        alCambiar?.();
        setPageSize(size);
        setPage(1);
      },
    },
  };
}
