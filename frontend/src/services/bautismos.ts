import { apiClient } from './api';
import type { BautismoPayload, PartidaBautismo } from '../domain/types';
import { motivoUpper, nombreUpper, sacerdoteUpper, up } from './partidas';

const toUpperPayload = (d: BautismoPayload) => ({
  ...d,
  numero_folio: up(d.numero_folio),
  numero_partida: up(d.numero_partida),
  observaciones: up(d.observaciones),
  nota_interna: up(d.nota_interna),
  sacerdote_celebrante: sacerdoteUpper(d.sacerdote_celebrante),
  sacerdote_certificador: sacerdoteUpper(d.sacerdote_certificador),
  bautizado: {
    ...d.bautizado,
    nombres: up(d.bautizado.nombres),
    apellido_paterno: up(d.bautizado.apellido_paterno),
    apellido_materno: up(d.bautizado.apellido_materno),
    ci: up(d.bautizado.ci),
    fecha_nacimiento: d.bautizado.fecha_nacimiento || null,
    lugar_nacimiento: up(d.bautizado.lugar_nacimiento),
    reg_civil_oficialia: up(d.bautizado.reg_civil_oficialia),
    reg_civil_libro: up(d.bautizado.reg_civil_libro),
    reg_civil_partida: up(d.bautizado.reg_civil_partida),
  },
  padre: nombreUpper(d.padre),
  madre: nombreUpper(d.madre),
  padrino: nombreUpper(d.padrino),
  madrina: nombreUpper(d.madrina),
  motivo_edicion: motivoUpper(d.motivo_edicion),
});

export const bautismosService = {
  /** Una página del listado (paginación y filtros de Búsqueda de Sacramentos en el backend). */
  listarBautismos: async (params: Record<string, string | number>): Promise<{ count: number; results: PartidaBautismo[] }> =>
    (await apiClient.get('/sacramentos/bautismos/', { params })).data,
  /** Últimas partidas (primera página del backend, ya filtrada por la capilla del usuario). */
  getBautismos: async (q?: string): Promise<PartidaBautismo[]> => {
    const res = await apiClient.get('/sacramentos/bautismos/', { params: { page_size: 100, q: q || undefined } });
    return res.data.results || res.data;
  },
  createBautismo: async (data: BautismoPayload): Promise<PartidaBautismo> => {
    const res = await apiClient.post('/sacramentos/bautismos/', toUpperPayload(data));
    return res.data;
  },
  updateBautismo: async (partidaId: string, data: BautismoPayload): Promise<PartidaBautismo> => {
    const res = await apiClient.put(`/sacramentos/bautismos/${partidaId}/`, toUpperPayload(data));
    return res.data;
  },
};

/** Extrae el mensaje real de error de la API (detail o primer error de campo). */
const primerTexto = (v: unknown): string | undefined => {
  if (typeof v === 'string') return v;
  if (Array.isArray(v)) return primerTexto(v[0]);
  if (v && typeof v === 'object') return primerTexto(Object.values(v)[0]);
  return undefined;
};

export const mensajeErrorApi = (err: unknown, porDefecto: string): string => {
  const data = (err as { response?: { data?: unknown } })?.response?.data;
  return (primerTexto(data) || porDefecto).toUpperCase();
};
