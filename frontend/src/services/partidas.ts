import { apiClient } from './api';
import type { LibroSacramental, Persona, PersonaNombre, SacerdoteRef } from '../domain/types';

export const up = (v?: string | null) => (v ? v.trim().toUpperCase() : '');

export const nombreUpper = (p?: PersonaNombre | null): PersonaNombre | null =>
  p && p.nombres.trim()
    ? { nombres: up(p.nombres), apellido_paterno: up(p.apellido_paterno), apellido_materno: up(p.apellido_materno) }
    : null;

export const sacerdoteUpper = (ref?: SacerdoteRef | null): SacerdoteRef | null => {
  if (!ref) return null;
  if ('id' in ref) return { id: ref.id };
  const n = nombreUpper(ref.nueva);
  return n ? { nueva: n } : null;
};

export type TipoLibro = 'BAUTISMO' | 'MATRIMONIO';
export type NuevoLibro = { capilla: string; numero_libro: string; fecha_apertura: string };

/** Operaciones comunes a las partidas escritas por casos de uso (ruta: 'bautismos' | 'matrimonios'). */
export const partidasService = {
  getLibros: async (tipo: TipoLibro): Promise<LibroSacramental[]> => {
    const res = await apiClient.get('/sacramentos/libros/', { params: { tipo_sacramento: tipo, all: 'true' } });
    return res.data.results || res.data;
  },
  createLibro: async (tipo: TipoLibro, data: NuevoLibro): Promise<LibroSacramental> => {
    const res = await apiClient.post('/sacramentos/libros/', { ...data, numero_libro: up(data.numero_libro), tipo_sacramento: tipo });
    return res.data;
  },
  getSacerdotes: async (): Promise<Persona[]> => {
    const res = await apiClient.get('/sacramentos/personas/', { params: { tipo_persona: 'SACERDOTE', page_size: 100 } });
    return res.data.results || res.data;
  },
  anular: async (ruta: string, partidaId: string, motivo: string): Promise<void> => {
    await apiClient.post(`/sacramentos/${ruta}/${partidaId}/anular/`, { motivo: motivo.trim().toUpperCase() });
  },
  reactivar: async (ruta: string, partidaId: string, motivo: string): Promise<void> => {
    await apiClient.post(`/sacramentos/${ruta}/${partidaId}/reactivar/`, { motivo: motivo.trim().toUpperCase() });
  },
  /** PDF del certificado (cuerpo para hoja membretada). Se pide con el token y se abre en otra pestaña. */
  abrirCertificado: async (ruta: string, partidaId: string, presbiteroId: string): Promise<void> => {
    const res = await apiClient.get(`/sacramentos/${ruta}/${partidaId}/certificado/`, {
      params: { presbitero: presbiteroId },
      responseType: 'blob',
    });
    const url = URL.createObjectURL(res.data);
    window.open(url, '_blank');
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  },
};
