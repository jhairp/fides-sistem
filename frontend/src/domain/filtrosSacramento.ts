/** Filtros de partidas que entiende el backend (filtrar_partidas en sacramentos/views.py). */
export interface FiltrosSacramento {
  nombres: string;
  apellido_paterno: string;
  apellido_materno: string;
  padre: string;
  madre: string;
  libro: string;
  folio: string;
  partida: string;
  tipo_sacramento: string;
  fecha_nac_desde: string;
  fecha_nac_hasta: string;
  fecha_desde: string;
  fecha_hasta: string;
}

export const filtrosVacios: FiltrosSacramento = {
  nombres: '',
  apellido_paterno: '',
  apellido_materno: '',
  padre: '',
  madre: '',
  libro: '',
  folio: '',
  partida: '',
  tipo_sacramento: '',
  fecha_nac_desde: '',
  fecha_nac_hasta: '',
  fecha_desde: '',
  fecha_hasta: '',
};

/** Solo los filtros con valor, listos para enviar como query params. */
export const paramsDeFiltros = (f: FiltrosSacramento): Record<string, string> =>
  Object.fromEntries(Object.entries(f).map(([k, v]) => [k, v.trim()]).filter(([, v]) => v));
