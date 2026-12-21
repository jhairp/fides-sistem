import { apiClient } from './api';
import type { CampoCertificado, ElementoPlantilla, PlantillaCertificado, TipoPlantilla } from '../domain/types';

const URL = '/sacramentos/plantillas-certificado/';

export interface PlantillaPayload {
  nombre: string;
  descripcion?: string;
  tipo_sacramento: TipoPlantilla;
  elementos: ElementoPlantilla[];
  presbitero_suscrito?: string;
  /** Capillas que usarán esta plantilla (dejan la base u otra plantilla del mismo sacramento) */
  capillas_ids: string[];
}

export const plantillasService = {
  listar: async (): Promise<PlantillaCertificado[]> => {
    const res = await apiClient.get(URL);
    return res.data.results || res.data;
  },
  campos: async (): Promise<Record<TipoPlantilla, CampoCertificado[]>> => (await apiClient.get(`${URL}campos/`)).data,
  crear: async (data: PlantillaPayload): Promise<PlantillaCertificado> => (await apiClient.post(URL, data)).data,
  actualizar: async (id: string, data: Partial<PlantillaPayload> & { estado?: string }): Promise<PlantillaCertificado> =>
    (await apiClient.patch(`${URL}${id}/`, data)).data,
  darDeBaja: async (id: string): Promise<PlantillaCertificado> => (await apiClient.delete(`${URL}${id}/`)).data,
  vistaPrevia: async (id: string, guias = false): Promise<Blob> =>
    (await apiClient.get(`${URL}${id}/vista_previa/`, { params: { guias: guias ? 1 : 0 }, responseType: 'blob' })).data,
  vistaPreviaBorrador: async (
    data: { tipo_sacramento: TipoPlantilla; elementos: ElementoPlantilla[]; presbitero_suscrito?: string; guias?: boolean },
  ): Promise<Blob> => (await apiClient.post(`${URL}vista_previa_borrador/`, data, { responseType: 'blob' })).data,
};
