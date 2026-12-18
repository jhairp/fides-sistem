/** Descarga una tabla como CSV (separador ";" y BOM para que Excel lo abra con tildes). Sin dependencias. */
export const descargarCsv = (nombre: string, filas: (string | number | null | undefined)[][]) => {
  const celda = (v: string | number | null | undefined) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const texto = filas.map((f) => f.map(celda).join(';')).join('\r\n');
  const url = URL.createObjectURL(new Blob(['\uFEFF' + texto], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = `${nombre}.csv`;
  a.click();
  URL.revokeObjectURL(url);
};

/** Monto para CSV: número con punto decimal, sin "Bs" */
export const num = (v: string | number | null | undefined) => Number(v || 0).toFixed(2);
