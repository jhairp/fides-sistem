import { apiClient } from './api';
import type { BautismoPayload, LibroSacramental, PartidaBautismo, Persona, PersonaRef } from '../domain/types';

const up = (v?: string | null) => (v ? v.trim().toUpperCase() : v);

const personaRefUpper = (ref?: PersonaRef | null): PersonaRef | null => {
  if (!ref) return null;
  if ('id' in ref) return { id: ref.id };
  const p = ref.nueva;
  return {
    nueva: {
      ...p,
      nombres: up(p.nombres) as string,
      apellido_paterno: up(p.apellido_paterno) as string,
      apellido_materno: up(p.apellido_materno) || undefined,
      ci: up(p.ci) || undefined,
      lugar_nacimiento: up(p.lugar_nacimiento) || undefined,
    },
  };
};

const toUpperPayload = (d: BautismoPayload): BautismoPayload => ({
  ...d,
  numero_folio: up(d.numero_folio) as string,
  numero_partida: up(d.numero_partida) as string,
  observaciones: up(d.observaciones) || '',
  bautizado: personaRefUpper(d.bautizado) as PersonaRef,
  padre: personaRefUpper(d.padre),
  madre: personaRefUpper(d.madre),
  padrino: personaRefUpper(d.padrino),
  madrina: personaRefUpper(d.madrina),
});

export const bautismosService = {
  /** Últimas partidas (primera página del backend, ya filtrada por jurisdicción). */
  getBautismos: async (): Promise<PartidaBautismo[]> => {
    const res = await apiClient.get('/sacramentos/bautismos/');
    return res.data.results || res.data;
  },
  getLibrosBautismo: async (): Promise<LibroSacramental[]> => {
    const res = await apiClient.get('/sacramentos/libros/', { params: { search: 'BAUTISMO' } });
    const libros: LibroSacramental[] = res.data.results || res.data;
    return libros.filter((l) => l.tipo_sacramento === 'BAUTISMO');
  },
  buscarPersonas: async (texto: string): Promise<Persona[]> => {
    const res = await apiClient.get('/sacramentos/personas/', { params: { search: texto } });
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
