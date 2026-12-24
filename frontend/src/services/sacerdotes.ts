import { apiClient } from './api';
import type { EstadoSacerdote, OpcionSacerdote, PersonaNombre, SacerdoteParroquia, VinculoSacerdote } from '../domain/types';
import { nombreUpper } from './partidas';

const RUTA = '/sacramentos/sacerdotes-parroquia/';

/** La parroquia, o una capilla suya. */
export type DestinoSacerdote = { parroquia: string } | { capilla: string };

// Sacerdotes propios e invitados de cada parroquia; sus capillas los comparten. El backend valida rol y jurisdicción.
export const sacerdotesService = {
  deParroquia: async (parroquia: string): Promise<SacerdoteParroquia[]> =>
    (await apiClient.get(RUTA, { params: { parroquia } })).data,
  /** Los que se pueden elegir en una partida o nota de la capilla; en un evento, solo los activos. */
  opciones: async (capilla: string): Promise<OpcionSacerdote[]> =>
    (await apiClient.get(`${RUTA}opciones/`, { params: { capilla } })).data,
  agregar: async (destino: DestinoSacerdote, vinculo: VinculoSacerdote, sacerdote: { persona: string } | { nueva: PersonaNombre }): Promise<SacerdoteParroquia> =>
    (await apiClient.post(RUTA, {
      ...destino, vinculo, ...('nueva' in sacerdote ? { nueva: nombreUpper(sacerdote.nueva) } : sacerdote),
    })).data,
  cambiarEstado: async (parroquia: string, personas: string[], estado: EstadoSacerdote): Promise<void> => {
    await apiClient.post(`${RUTA}estado/`, { parroquia, personas, estado });
  },
  quitar: async (id: string): Promise<void> => { await apiClient.delete(`${RUTA}${id}/`); },
};
