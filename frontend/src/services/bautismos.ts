import { apiClient } from './api';
import type {
  BautismoPayload,
  LibroSacramental,
  PartidaBautismo,
  Persona,
  PersonaNombre,
  SacerdoteRef,
} from '../domain/types';

const up = (v?: string | null) => (v ? v.trim().toUpperCase() : '');

const nombreUpper = (p?: PersonaNombre | null): PersonaNombre | null =>
  p && p.nombres.trim()
    ? { nombres: up(p.nombres), apellido_paterno: up(p.apellido_paterno), apellido_materno: up(p.apellido_materno) }
    : null;

const sacerdoteUpper = (ref?: SacerdoteRef | null): SacerdoteRef | null => {
  if (!ref) return null;
  if ('id' in ref) return { id: ref.id };
  const n = nombreUpper(ref.nueva);
  return n ? { nueva: n } : null;
};

const toUpperPayload = (d: BautismoPayload) => ({
  ...d,
  numero_folio: up(d.numero_folio),
  numero_partida: up(d.numero_partida),
  observaciones: up(d.observaciones),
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
});

export const bautismosService = {
  /** Últimas partidas (primera página del backend, ya filtrada por la capilla del usuario). */
  getBautismos: async (q?: string): Promise<PartidaBautismo[]> => {
    const res = await apiClient.get('/sacramentos/bautismos/', { params: { page_size: 100, q: q || undefined } });
    return res.data.results || res.data;
  },
  getLibrosBautismo: async (): Promise<LibroSacramental[]> => {
    const res = await apiClient.get('/sacramentos/libros/', { params: { tipo_sacramento: 'BAUTISMO', all: 'true' } });
    return res.data.results || res.data;
  },
  createLibro: async (data: { capilla: string; numero_libro: string; fecha_apertura: string }): Promise<LibroSacramental> => {
    const res = await apiClient.post('/sacramentos/libros/', {
      ...data,
      numero_libro: up(data.numero_libro),
      tipo_sacramento: 'BAUTISMO',
    });
    return res.data;
  },
  getSacerdotes: async (): Promise<Persona[]> => {
    const res = await apiClient.get('/sacramentos/personas/', { params: { tipo_persona: 'SACERDOTE', page_size: 100 } });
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
  anularBautismo: async (partidaId: string, motivo: string): Promise<PartidaBautismo> => {
    const res = await apiClient.post(`/sacramentos/bautismos/${partidaId}/anular/`, {
      motivo: motivo.trim().toUpperCase(),
    });
    return res.data;
  },
  /** PDF del certificado (cuerpo para hoja membretada). Se pide con el token y se abre en otra pestaña. */
  abrirCertificado: async (partidaId: string, presbiteroId: string): Promise<void> => {
    const res = await apiClient.get(`/sacramentos/bautismos/${partidaId}/certificado/`, {
      params: { presbitero: presbiteroId },
      responseType: 'blob',
    });
    const url = URL.createObjectURL(res.data);
    window.open(url, '_blank');
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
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
