import { apiClient } from './api';
import type { Capilla, LibroSacramental, Parroquia } from '../domain/types';

const lista = <T,>(data: { results?: T[] } | T[]): T[] => (Array.isArray(data) ? data : data.results || []);

// Parroquias, capillas y libros. El backend aplica permisos por rol y jurisdicción.
export const institucionService = {
  getParroquias: async (): Promise<Parroquia[]> =>
    lista<Parroquia>((await apiClient.get('/sacramentos/parroquias/', { params: { page_size: 100 } })).data),
  guardarParroquia: async (p: Partial<Parroquia>): Promise<Parroquia> =>
    p.id
      ? (await apiClient.patch(`/sacramentos/parroquias/${p.id}/`, p)).data
      : (await apiClient.post('/sacramentos/parroquias/', p)).data,
  // Baja lógica con DELETE; reactivar con PATCH
  cambiarEstadoParroquia: async (p: Parroquia) =>
    p.estado === 'INACTIVA'
      ? apiClient.patch(`/sacramentos/parroquias/${p.id}/`, { estado: 'ACTIVA' })
      : apiClient.delete(`/sacramentos/parroquias/${p.id}/`),

  getCapillas: async (): Promise<Capilla[]> =>
    lista<Capilla>((await apiClient.get('/sacramentos/capillas/', { params: { all: 'true' } })).data),
  guardarCapilla: async (c: Record<string, unknown>, id?: string): Promise<Capilla> =>
    id
      ? (await apiClient.patch(`/sacramentos/capillas/${id}/`, c)).data
      : (await apiClient.post('/sacramentos/capillas/', c)).data,
  subirFotoCapilla: async (capilla: string, imagen: File): Promise<string> => {
    const datos = new FormData();
    datos.append('imagen', imagen);
    return (await apiClient.post(`/sacramentos/capillas/${capilla}/fotos/`, datos, { headers: { 'Content-Type': 'multipart/form-data' } })).data.id;
  },
  quitarFotoCapilla: async (capilla: string, foto: string) => apiClient.delete(`/sacramentos/capillas/${capilla}/fotos/${foto}/`),
  cambiarEstadoCapilla: async (c: Capilla) =>
    c.estado === 'INACTIVA'
      ? apiClient.patch(`/sacramentos/capillas/${c.id}/`, { estado: 'ACTIVA' })
      : apiClient.delete(`/sacramentos/capillas/${c.id}/`),

  getLibros: async (filtros: { tipo_sacramento?: string; estado?: string; capilla?: string }): Promise<LibroSacramental[]> =>
    lista<LibroSacramental>((await apiClient.get('/sacramentos/libros/', {
      params: {
        all: 'true',
        tipo_sacramento: filtros.tipo_sacramento || undefined,
        estado: filtros.estado || undefined,
        capilla: filtros.capilla || undefined,
      },
    })).data),
  guardarLibro: async (l: Partial<LibroSacramental>): Promise<LibroSacramental> =>
    l.id
      ? (await apiClient.patch(`/sacramentos/libros/${l.id}/`, l)).data
      : (await apiClient.post('/sacramentos/libros/', l)).data,
};
