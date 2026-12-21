import { apiClient } from './api';
import type { PrecioCertificado, TipoPlantilla } from '../domain/types';

const URL = '/sacramentos/precios-certificado/';

export interface PrecioPayload {
  capilla?: string;
  tipo_sacramento?: TipoPlantilla;
  precio?: string;
  cuenta_contable?: string | null;
  estado?: 'ACTIVO' | 'INACTIVO';
}

export const preciosCertificadoService = {
  /** Precios de la jurisdicción del usuario; con capilla, solo los de esa capilla. */
  listar: async (capilla?: string): Promise<PrecioCertificado[]> =>
    (await apiClient.get(URL, { params: { capilla: capilla || undefined } })).data,
  crear: async (datos: PrecioPayload): Promise<PrecioCertificado> => (await apiClient.post(URL, datos)).data,
  actualizar: async (id: string, datos: PrecioPayload): Promise<PrecioCertificado> =>
    (await apiClient.patch(`${URL}${id}/`, datos)).data,
};
