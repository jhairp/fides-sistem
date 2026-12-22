import { apiClient } from './api';
import type { EstadoPersona, Persona } from '../domain/types';
import { up } from './partidas';

const toUpper = (p: Persona): Persona => ({
  ...p,
  nombres: up(p.nombres),
  apellido_paterno: up(p.apellido_paterno),
  apellido_materno: up(p.apellido_materno),
  ci: up(p.ci),
  lugar_nacimiento: up(p.lugar_nacimiento),
  fecha_nacimiento: p.fecha_nacimiento || undefined,
});

export const personasService = {
  getPersonas: async (filtros: { search?: string; estado?: string; tipo_persona?: string; page?: number; page_size?: number }): Promise<{ count: number; results: Persona[] }> => {
    const res = await apiClient.get('/sacramentos/personas/', {
      params: {
        page: filtros.page,
        page_size: filtros.page_size ?? 100,
        search: filtros.search || undefined,
        estado: filtros.estado || undefined,
        tipo_persona: filtros.tipo_persona || undefined,
      },
    });
    return { count: res.data.count ?? res.data.length, results: res.data.results || res.data };
  },
  posiblesDuplicados: async (p: Persona): Promise<Persona[]> => {
    const res = await apiClient.get('/sacramentos/personas/posibles_duplicados/', {
      params: {
        ci: up(p.ci) || undefined,
        nombres: up(p.nombres),
        apellido_paterno: up(p.apellido_paterno),
        fecha_nacimiento: p.fecha_nacimiento || undefined,
        excluir: p.id,
      },
    });
    return res.data;
  },
  createPersona: async (p: Persona): Promise<Persona> => (await apiClient.post('/sacramentos/personas/', toUpper(p))).data,
  updatePersona: async (p: Persona): Promise<Persona> =>
    (await apiClient.patch(`/sacramentos/personas/${p.id}/`, toUpper(p))).data,
  cambiarEstado: async (id: string, estado: EstadoPersona): Promise<Persona> =>
    estado === 'INACTIVO'
      ? (await apiClient.delete(`/sacramentos/personas/${id}/`)).data
      : (await apiClient.patch(`/sacramentos/personas/${id}/`, { estado })).data,
};
